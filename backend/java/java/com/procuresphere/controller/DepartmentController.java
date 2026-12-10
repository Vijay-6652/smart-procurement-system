package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.*;
import com.procuresphere.repository.*;
import com.procuresphere.service.AuditService;
import com.procuresphere.service.WorkflowService;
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
@RequestMapping("/department")
public class DepartmentController {

    @Autowired private RequisitionRepository requisitionRepository;
    @Autowired private RequisitionItemRepository requisitionItemRepository;
    @Autowired private DepartmentRepository departmentRepository;
    @Autowired private CategoryRepository categoryRepository;
    @Autowired private SupplierRepository supplierRepository;
    @Autowired private UserRepository userRepository;
    @Autowired private WorkflowService workflowService;
    @Autowired private AuditService auditService;

    private Long getUserId(HttpSession session) {
        return (Long) session.getAttribute("userId");
    }

    private synchronized String generatePrNumber() {
        int year = LocalDate.now().getYear();
        String prefix = "PR-" + year + "-";
        int max = 0;
        for (Requisition r : requisitionRepository.findAll()) {
            if (r.getPrNumber() != null && r.getPrNumber().startsWith(prefix)) {
                try {
                    int n = Integer.parseInt(r.getPrNumber().substring(prefix.length()));
                    if (n > max) max = n;
                } catch (Exception ignored) {}
            }
        }
        return String.format("%s%04d", prefix, max + 1);
    }

    @GetMapping("/dashboard")
    public String dashboard(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        User user = userRepository.findById(userId).orElse(null);
        if (user == null) return "redirect:/auth/login";

        List<Requisition> allUserPrs = requisitionRepository.findByRequesterIdOrderByCreatedAtDesc(userId);
        List<Requisition> myPrs = allUserPrs.size() > 10 ? allUserPrs.subList(0, 10) : allUserPrs;

        Map<String, Long> statusCounts = new HashMap<>();
        for (String s : List.of("Draft", "Pending", "Approved", "Rejected", "Ordered")) {
            long count = allUserPrs.stream().filter(r -> s.equalsIgnoreCase(r.getStatus())).count();
            statusCounts.put(s, count);
        }

        Map<String, Object> budgetInfo = null;
        if (user.getDepartment() != null) {
            Department d = user.getDepartment();
            budgetInfo = new HashMap<>();
            budgetInfo.put("budget", d.getBudget());
            budgetInfo.put("used", d.getUsedBudget());
            budgetInfo.put("remaining", d.getRemainingBudget());
            budgetInfo.put("pct", d.getBudgetUtilizationPct());
        }

        model.addAttribute("my_prs", myPrs);
        model.addAttribute("status_counts", statusCounts);
        model.addAttribute("budget_info", budgetInfo);
        return "department/dashboard";
    }

    @GetMapping("/create-pr")
    public String createPrPage(HttpSession session, Model model) {
        if (getUserId(session) == null) return "redirect:/auth/login";
        model.addAttribute("categories", categoryRepository.findAll());
        model.addAttribute("suppliers", supplierRepository.findByStatus("Active"));
        return "department/create_pr";
    }

    @PostMapping("/create-pr")
    @Transactional
    public String handleCreatePr(
        @RequestParam(defaultValue = "draft") String action,
        @RequestParam(defaultValue = "Normal") String urgency,
        @RequestParam(required = false) String notes,
        @RequestParam(required = false) String required_by,
        @RequestParam(name = "item_name[]", required = false) String[] itemNames,
        @RequestParam(name = "quantity[]", required = false) Double[] quantities,
        @RequestParam(name = "unit_price[]", required = false) Double[] unitPrices,
        @RequestParam(name = "unit[]", required = false) String[] units,
        @RequestParam(name = "category_id[]", required = false) Long[] categoryIds,
        @RequestParam(name = "justification[]", required = false) String[] justifications,
        @RequestParam(name = "preferred_supplier_id[]", required = false) Long[] preferredSupplierIds,
        HttpSession session, HttpServletRequest request
    ) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        User user = userRepository.findById(userId).orElse(null);
        if (user == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();

        Requisition pr = new Requisition();
        pr.setPrNumber(generatePrNumber());
        pr.setDepartmentId(user.getDepartmentId() != null ? user.getDepartmentId() : 1L);
        pr.setRequesterId(user.getId());
        pr.setStatus("Draft");
        pr.setUrgency(urgency);
        pr.setNotes(notes != null ? notes.trim() : null);

        if (required_by != null && !required_by.isBlank()) {
            try {
                pr.setRequiredBy(LocalDate.parse(required_by));
            } catch (Exception ignored) {}
        }
        pr.setCreatedAt(LocalDateTime.now());
        pr.setUpdatedAt(LocalDateTime.now());
        pr = requisitionRepository.save(pr);

        double totalAmount = 0.0;
        int itemCount = 0;
        if (itemNames != null) {
            for (int i = 0; i < itemNames.length; i++) {
                String name = itemNames[i];
                if (name == null || name.isBlank()) continue;

                RequisitionItem item = new RequisitionItem();
                item.setRequisitionId(pr.getId());
                item.setItemName(name.trim());
                item.setQuantity(quantities != null && i < quantities.length && quantities[i] != null ? quantities[i] : 1.0);
                item.setUnitPrice(unitPrices != null && i < unitPrices.length && unitPrices[i] != null ? unitPrices[i] : 0.0);
                item.setUnit(units != null && i < units.length && units[i] != null ? units[i] : "Units");
                item.setJustification(justifications != null && i < justifications.length ? justifications[i] : null);
                if (categoryIds != null && i < categoryIds.length) item.setCategoryId(categoryIds[i]);
                if (preferredSupplierIds != null && i < preferredSupplierIds.length) item.setPreferredSupplierId(preferredSupplierIds[i]);

                requisitionItemRepository.save(item);
                totalAmount += item.getTotalPrice();
                itemCount++;
            }
        }

        pr.setTotalAmount(totalAmount);

        if ("submit".equalsIgnoreCase(action)) {
            if (itemCount == 0) {
                flashes.add(new FlashMessage("danger", "Add at least one line item before submitting."));
                session.setAttribute("flash_messages", flashes);
                return "redirect:/department/create-pr";
            }
            pr.setSubmittedAt(LocalDateTime.now());
            requisitionRepository.save(pr);
            workflowService.createApprovalChain(pr);
            auditService.log(userId, "SUBMIT_PR", "Requisition", pr.getId(), null, null, "Submitted PR " + pr.getPrNumber(), request);
            flashes.add(new FlashMessage("success", "PR " + pr.getPrNumber() + " submitted for approval."));
        } else {
            requisitionRepository.save(pr);
            auditService.log(userId, "CREATE_PR_DRAFT", "Requisition", pr.getId(), null, null, "Created draft PR " + pr.getPrNumber(), request);
            flashes.add(new FlashMessage("success", "PR " + pr.getPrNumber() + " saved as draft."));
        }

        session.setAttribute("flash_messages", flashes);
        return "redirect:/department/pr/" + pr.getId();
    }

    @GetMapping("/pr/{id}")
    public String prDetail(@PathVariable Long id, HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Requisition pr = requisitionRepository.findById(id).orElse(null);
        if (pr == null) return "redirect:/department/dashboard";

        model.addAttribute("pr", pr);
        return "department/pr_detail";
    }

    @GetMapping("/pr/{id}/edit")
    public String editPrPage(@PathVariable Long id, HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Requisition pr = requisitionRepository.findById(id).orElse(null);
        if (pr == null) return "redirect:/department/dashboard";

        model.addAttribute("pr", pr);
        model.addAttribute("categories", categoryRepository.findAll());
        model.addAttribute("suppliers", supplierRepository.findByStatus("Active"));
        return "department/edit_pr";
    }

    @PostMapping("/pr/{id}/cancel")
    public String cancelPr(@PathVariable Long id, HttpSession session, HttpServletRequest request) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();
        requisitionRepository.findById(id).ifPresent(pr -> {
            if ("Ordered".equalsIgnoreCase(pr.getStatus()) || "Approved".equalsIgnoreCase(pr.getStatus())) {
                flashes.add(new FlashMessage("danger", "Cannot cancel an ordered/approved PR."));
            } else {
                pr.setStatus("Cancelled");
                requisitionRepository.save(pr);
                auditService.log(userId, "CANCEL_PR", "Requisition", pr.getId(), null, null, "Cancelled PR", request);
                flashes.add(new FlashMessage("warning", "PR " + pr.getPrNumber() + " cancelled."));
            }
        });

        session.setAttribute("flash_messages", flashes);
        return "redirect:/department/dashboard";
    }

    @GetMapping("/my-requisitions")
    public String myRequisitions(@RequestParam(required = false) String status, HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<Requisition> prs = requisitionRepository.findByRequesterIdOrderByCreatedAtDesc(userId);
        if (status != null && !status.isBlank()) {
            prs = prs.stream().filter(p -> status.equalsIgnoreCase(p.getStatus())).toList();
        }

        model.addAttribute("prs", prs);
        model.addAttribute("status_filter", status != null ? status : "");
        return "department/my_requisitions";
    }
}
