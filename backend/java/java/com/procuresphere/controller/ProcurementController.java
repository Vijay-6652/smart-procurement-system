package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.*;
import com.procuresphere.repository.*;
import com.procuresphere.service.AuditService;
import com.procuresphere.service.NotificationService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.*;

@Controller
@RequestMapping("/procurement")
public class ProcurementController {

    @Autowired private RequisitionRepository requisitionRepository;
    @Autowired private PurchaseOrderRepository purchaseOrderRepository;
    @Autowired private POItemRepository poItemRepository;
    @Autowired private SupplierRepository supplierRepository;
    @Autowired private DepartmentRepository departmentRepository;
    @Autowired private GoodsReceiptRepository goodsReceiptRepository;
    @Autowired private InvoiceRepository invoiceRepository;
    @Autowired private SupplierRatingRepository supplierRatingRepository;
    @Autowired private NotificationService notificationService;
    @Autowired private AuditService auditService;

    private Long getUserId(HttpSession session) {
        return (Long) session.getAttribute("userId");
    }

    private synchronized String generatePoNumber() {
        int year = LocalDate.now().getYear();
        String prefix = "PO-" + year + "-";
        int max = 0;
        for (PurchaseOrder po : purchaseOrderRepository.findAll()) {
            if (po.getPoNumber() != null && po.getPoNumber().startsWith(prefix)) {
                try {
                    int n = Integer.parseInt(po.getPoNumber().substring(prefix.length()));
                    if (n > max) max = n;
                } catch (Exception ignored) {}
            }
        }
        return String.format("%s%04d", prefix, max + 1);
    }

    @GetMapping("/dashboard")
    public String dashboard(HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";

        List<Requisition> approvedPrs = requisitionRepository.findByStatusOrderByCreatedAtDesc("Approved");
        List<PurchaseOrder> openPos = purchaseOrderRepository.findAll().stream()
            .filter(po -> !"Closed".equalsIgnoreCase(po.getStatus()) && !"Cancelled".equalsIgnoreCase(po.getStatus()))
            .sorted((a, b) -> b.getCreatedAt().compareTo(a.getCreatedAt()))
            .toList();

        double totalSpend = 0.0;
        for (PurchaseOrder po : purchaseOrderRepository.findAll()) {
            if (po.getTotalAmount() != null) totalSpend += po.getTotalAmount();
        }

        Map<String, Object> stats = new HashMap<>();
        stats.put("approved_prs", approvedPrs.size());
        stats.put("open_pos", openPos.size());
        stats.put("total_spend", totalSpend);
        stats.put("deliveries_due", 0);

        List<Supplier> activeSuppliers = supplierRepository.findByStatus("Active");

        model.addAttribute("approved_prs", approvedPrs);
        model.addAttribute("open_pos", openPos);
        model.addAttribute("stats", stats);
        model.addAttribute("top_suppliers", activeSuppliers.size() > 5 ? activeSuppliers.subList(0, 5) : activeSuppliers);
        return "procurement/dashboard";
    }

    @GetMapping("/approved-prs")
    public String approvedPrs(HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";
        model.addAttribute("approved_prs", requisitionRepository.findByStatusOrderByCreatedAtDesc("Approved"));
        return "procurement/approved_prs";
    }

    @GetMapping("/create-po/{prId}")
    public String createPoPage(@PathVariable Long prId, HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";
        Requisition pr = requisitionRepository.findById(prId).orElse(null);
        if (pr == null) return "redirect:/procurement/approved-prs";

        model.addAttribute("pr", pr);
        model.addAttribute("suppliers", supplierRepository.findByStatus("Active"));
        return "procurement/create_po";
    }

    @PostMapping("/create-po/{prId}")
    @Transactional
    public String handleCreatePo(
        @PathVariable Long prId,
        @RequestParam Long supplier_id,
        @RequestParam(required = false) String delivery_date,
        @RequestParam(required = false) String delivery_address,
        @RequestParam(required = false) String terms,
        @RequestParam(defaultValue = "0.0") Double tax_amount,
        @RequestParam(defaultValue = "0.0") Double discount_amount,
        @RequestParam(required = false) String notes,
        HttpSession session, HttpServletRequest request
    ) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Requisition pr = requisitionRepository.findById(prId).orElse(null);
        if (pr == null) return "redirect:/procurement/approved-prs";

        List<FlashMessage> flashes = new ArrayList<>();

        PurchaseOrder po = new PurchaseOrder();
        po.setPoNumber(generatePoNumber());
        po.setRequisitionId(pr.getId());
        po.setSupplierId(supplier_id);
        po.setOfficerId(userId);
        po.setStatus("Created");
        po.setDeliveryAddress(delivery_address);
        po.setTerms(terms);
        po.setTaxAmount(tax_amount != null ? tax_amount : 0.0);
        po.setDiscountAmount(discount_amount != null ? discount_amount : 0.0);
        po.setNotes(notes);
        if (delivery_date != null && !delivery_date.isBlank()) {
            try { po.setDeliveryDate(LocalDate.parse(delivery_date)); } catch (Exception ignored) {}
        }
        po.setCreatedAt(LocalDateTime.now());
        po.setUpdatedAt(LocalDateTime.now());
        po = purchaseOrderRepository.save(po);

        double totalAmount = 0.0;
        for (RequisitionItem prItem : pr.getItems()) {
            POItem poItem = new POItem();
            poItem.setPoId(po.getId());
            poItem.setItemName(prItem.getItemName());
            poItem.setDescription(prItem.getDescription());
            poItem.setQuantity(prItem.getQuantity());
            poItem.setUnit(prItem.getUnit());
            poItem.setUnitPrice(prItem.getUnitPrice());
            poItem.setDeliveredQuantity(0.0);
            poItemRepository.save(poItem);
            totalAmount += poItem.getTotalPrice();
        }

        po.setTotalAmount(totalAmount);
        final PurchaseOrder savedPo = purchaseOrderRepository.save(po);

        pr.setStatus("Ordered");
        requisitionRepository.save(pr);

        // Update department budget
        if (pr.getDepartmentId() != null) {
            departmentRepository.findById(pr.getDepartmentId()).ifPresent(d -> {
                d.setUsedBudget(d.getUsedBudget() + savedPo.getTotalAmount());
                departmentRepository.save(d);
            });
        }

        supplierRepository.findById(supplier_id).ifPresent(s -> {
            if (s.getUserId() != null) {
                notificationService.notifyUser(s.getUserId(), "New Purchase Order " + savedPo.getPoNumber() + " has been issued to you.", "bi-file-earmark-text", "/supplier/po/" + savedPo.getId());
            }
        });

        notificationService.notifyUser(pr.getRequesterId(), "PO " + savedPo.getPoNumber() + " created for your PR " + pr.getPrNumber() + ".", "bi-cart-check", "/department/pr/" + pr.getId());
        auditService.log(userId, "CREATE_PO", "PurchaseOrder", savedPo.getId(), null, null, "Created PO " + savedPo.getPoNumber(), request);

        flashes.add(new FlashMessage("success", "PO " + savedPo.getPoNumber() + " created successfully."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/procurement/po/" + savedPo.getId();
    }

    @GetMapping("/po-list")
    public String poList(@RequestParam(required = false) String status, HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";

        List<PurchaseOrder> pos = (status != null && !status.isBlank())
            ? purchaseOrderRepository.findByStatusOrderByCreatedAtDesc(status)
            : purchaseOrderRepository.findAllByOrderByCreatedAtDesc();

        model.addAttribute("pos", pos);
        model.addAttribute("status_filter", status != null ? status : "");
        return "procurement/po_list";
    }

    @GetMapping("/po/{id}")
    public String poDetail(@PathVariable Long id, HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";

        PurchaseOrder po = purchaseOrderRepository.findById(id).orElse(null);
        if (po == null) return "redirect:/procurement/po-list";

        List<GoodsReceipt> grs = goodsReceiptRepository.findByPoId(po.getId());
        List<Invoice> invs = invoiceRepository.findByPoId(po.getId());
        po.setGoodsReceipts(grs);
        po.setInvoices(invs);
        model.addAttribute("po", po);
        model.addAttribute("goods_receipts", grs);
        model.addAttribute("invoices", invs);
        return "procurement/po_detail";
    }

    @PostMapping("/po/{id}/status")
    public String updatePoStatus(
        @PathVariable Long id,
        @RequestParam String status,
        HttpSession session, HttpServletRequest request
    ) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();
        purchaseOrderRepository.findById(id).ifPresent(po -> {
            po.setStatus(status);
            po.setUpdatedAt(LocalDateTime.now());
            purchaseOrderRepository.save(po);
            auditService.log(userId, "UPDATE_PO_STATUS", "PurchaseOrder", po.getId(), null, null, "Updated status to " + status, request);
            flashes.add(new FlashMessage("success", "PO status updated to " + status + "."));
        });

        session.setAttribute("flash_messages", flashes);
        return "redirect:/procurement/po/" + id;
    }

    @GetMapping("/supplier-performance")
    public String supplierPerformance(HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";
        model.addAttribute("suppliers", supplierRepository.findAll());
        return "procurement/supplier_performance";
    }
}
