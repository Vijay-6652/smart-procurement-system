package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.GoodsReceipt;
import com.procuresphere.model.Invoice;
import com.procuresphere.model.PurchaseOrder;
import com.procuresphere.model.Supplier;
import com.procuresphere.repository.GoodsReceiptRepository;
import com.procuresphere.repository.InvoiceRepository;
import com.procuresphere.repository.PurchaseOrderRepository;
import com.procuresphere.repository.SupplierRepository;
import com.procuresphere.service.AuditService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Controller
@RequestMapping("/supplier")
public class SupplierPortalController {

    @Autowired private SupplierRepository supplierRepository;
    @Autowired private PurchaseOrderRepository purchaseOrderRepository;
    @Autowired private GoodsReceiptRepository goodsReceiptRepository;
    @Autowired private InvoiceRepository invoiceRepository;
    @Autowired private AuditService auditService;

    private Long getUserId(HttpSession session) {
        return (Long) session.getAttribute("userId");
    }

    @GetMapping("/dashboard")
    public String dashboard(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Supplier s = supplierRepository.findByUserId(userId).orElse(null);
        if (s == null) {
            // Check if there's any supplier or fallback
            List<Supplier> all = supplierRepository.findAll();
            if (!all.isEmpty()) s = all.get(0);
        }

        List<PurchaseOrder> pos = s != null
            ? purchaseOrderRepository.findBySupplierIdOrderByCreatedAtDesc(s.getId())
            : List.of();

        model.addAttribute("supplier", s);
        model.addAttribute("pos", pos);
        return "supplier/dashboard";
    }

    @GetMapping("/my-pos")
    public String myPos(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Supplier s = supplierRepository.findByUserId(userId).orElse(null);
        if (s == null) {
            List<Supplier> all = supplierRepository.findAll();
            if (!all.isEmpty()) s = all.get(0);
        }

        List<PurchaseOrder> pos = s != null
            ? purchaseOrderRepository.findBySupplierIdOrderByCreatedAtDesc(s.getId())
            : List.of();

        model.addAttribute("pos", pos);
        return "supplier/my_pos";
    }

    @GetMapping("/po/{id}")
    public String poDetail(@PathVariable Long id, HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";

        PurchaseOrder po = purchaseOrderRepository.findById(id).orElse(null);
        if (po == null) return "redirect:/supplier/my-pos";

        List<GoodsReceipt> grs = goodsReceiptRepository.findByPoId(po.getId());
        List<Invoice> invs = invoiceRepository.findByPoId(po.getId());
        po.setGoodsReceipts(grs);
        po.setInvoices(invs);
        model.addAttribute("po", po);
        model.addAttribute("goods_receipts", grs);
        model.addAttribute("invoices", invs);
        return "supplier/po_detail";
    }

    @PostMapping("/po/{id}/acknowledge")
    public String acknowledgePo(@PathVariable Long id, HttpSession session, HttpServletRequest request) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();
        purchaseOrderRepository.findById(id).ifPresent(po -> {
            po.setStatus("Acknowledged");
            po.setAcknowledgedAt(LocalDateTime.now());
            purchaseOrderRepository.save(po);
            auditService.log(userId, "ACKNOWLEDGE_PO", "PurchaseOrder", po.getId(), null, null, "Supplier acknowledged PO", request);
            flashes.add(new FlashMessage("success", "PO " + po.getPoNumber() + " acknowledged."));
        });

        session.setAttribute("flash_messages", flashes);
        return "redirect:/supplier/po/" + id;
    }

    @GetMapping("/profile")
    public String profile(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Supplier s = supplierRepository.findByUserId(userId).orElse(null);
        if (s == null) {
            List<Supplier> all = supplierRepository.findAll();
            if (!all.isEmpty()) s = all.get(0);
        }

        model.addAttribute("supplier", s);
        return "supplier/profile";
    }

    @PostMapping("/profile")
    public String updateProfile(
        @RequestParam(required = false) String contact_person,
        @RequestParam(required = false) String phone,
        @RequestParam(required = false) String address,
        @RequestParam(required = false) String bank_name,
        @RequestParam(required = false) String bank_account,
        @RequestParam(required = false) String bank_ifsc,
        HttpSession session, HttpServletRequest request
    ) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();
        Supplier s = supplierRepository.findByUserId(userId).orElse(null);
        if (s != null) {
            if (contact_person != null) s.setContactPerson(contact_person.trim());
            if (phone != null) s.setPhone(phone.trim());
            if (address != null) s.setAddress(address.trim());
            if (bank_name != null) s.setBankName(bank_name.trim());
            if (bank_account != null) s.setBankAccount(bank_account.trim());
            if (bank_ifsc != null) s.setBankIfsc(bank_ifsc.trim());
            supplierRepository.save(s);
            auditService.log(userId, "UPDATE_SUPPLIER_PROFILE", "Supplier", s.getId(), null, null, "Updated profile", request);
            flashes.add(new FlashMessage("success", "Profile updated successfully."));
        }

        session.setAttribute("flash_messages", flashes);
        return "redirect:/supplier/profile";
    }
}
