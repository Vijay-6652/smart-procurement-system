package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.*;
import com.procuresphere.repository.*;
import com.procuresphere.service.AuditService;
import com.procuresphere.service.NotificationService;
import com.procuresphere.util.PageWrapper;
import com.procuresphere.util.PasswordUtil;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.*;

@Controller
@RequestMapping("/admin")
public class AdminController {

    @Autowired private UserRepository userRepository;
    @Autowired private DepartmentRepository departmentRepository;
    @Autowired private CategoryRepository categoryRepository;
    @Autowired private SupplierRepository supplierRepository;
    @Autowired private RequisitionRepository requisitionRepository;
    @Autowired private PurchaseOrderRepository purchaseOrderRepository;
    @Autowired private ApprovalRuleRepository approvalRuleRepository;
    @Autowired private ApprovalRepository approvalRepository;
    @Autowired private AuditLogRepository auditLogRepository;
    @Autowired private SupplierRatingRepository supplierRatingRepository;
    @Autowired private ContactMessageRepository contactMessageRepository;
    @Autowired private AuditService auditService;
    @Autowired private NotificationService notificationService;

    private boolean checkAdmin(HttpSession session) {
        Object role = session.getAttribute("userRole");
        return role != null && "Admin".equalsIgnoreCase(role.toString());
    }

    @GetMapping("/dashboard")
    public String dashboard(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";

        Map<String, Object> stats = new HashMap<>();
        stats.put("total_users", userRepository.count());
        stats.put("active_suppliers", supplierRepository.countByStatus("Active"));
        stats.put("pending_suppliers", supplierRepository.countByStatus("Pending Validation"));
        stats.put("total_prs", requisitionRepository.count());
        stats.put("pending_prs", requisitionRepository.countByStatus("Pending"));
        stats.put("total_pos", purchaseOrderRepository.count());

        double totalSpend = 0.0;
        for (PurchaseOrder po : purchaseOrderRepository.findAll()) {
            if (po.getTotalAmount() != null) totalSpend += po.getTotalAmount();
        }
        stats.put("total_spend", totalSpend);
        stats.put("total_departments", departmentRepository.count());

        List<Requisition> allPrs = requisitionRepository.findAllByOrderByCreatedAtDesc();
        List<Requisition> recentPrs = allPrs.size() > 10 ? allPrs.subList(0, 10) : allPrs;
        List<AuditLog> recentLogs = auditLogRepository.findTop10ByOrderByTimestampDesc();
        List<Supplier> pendingSuppliers = supplierRepository.findByStatus("Pending Validation");
        long unreadContact = contactMessageRepository.countByIsReadFalse();

        // dept_spend for charts
        Map<String, Double> deptSpendMap = new HashMap<>();
        for (PurchaseOrder po : purchaseOrderRepository.findAll()) {
            if (po.getRequisitionId() != null) {
                requisitionRepository.findById(po.getRequisitionId()).ifPresent(req -> {
                    if (req.getDepartment() != null) {
                        String dName = req.getDepartment().getName();
                        deptSpendMap.put(dName, deptSpendMap.getOrDefault(dName, 0.0) + (po.getTotalAmount() != null ? po.getTotalAmount() : 0.0));
                    }
                });
            }
        }
        List<Map<String, Object>> deptSpendList = new ArrayList<>();
        for (Map.Entry<String, Double> entry : deptSpendMap.entrySet()) {
            Map<String, Object> m = new HashMap<>();
            m.put("name", entry.getKey());
            m.put("amt", entry.getValue());
            deptSpendList.add(m);
        }

        model.addAttribute("stats", stats);
        model.addAttribute("recent_prs", recentPrs);
        model.addAttribute("recent_logs", recentLogs);
        model.addAttribute("pending_suppliers", pendingSuppliers);
        model.addAttribute("contact_messages", unreadContact);
        model.addAttribute("dept_spend", deptSpendList);

        return "admin/dashboard";
    }

    @GetMapping("/users")
    public String users(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        model.addAttribute("users", userRepository.findAll());
        model.addAttribute("departments", departmentRepository.findAll());
        model.addAttribute("roles", List.of("Admin", "Department User", "Approver", "Procurement Officer", "Supplier"));
        return "admin/users";
    }

    @PostMapping("/users/create")
    public String createUser(
        @RequestParam String email,
        @RequestParam String full_name,
        @RequestParam String role,
        @RequestParam(required = false) String phone,
        @RequestParam(required = false) Long department_id,
        @RequestParam(required = false) String password,
        HttpSession session, HttpServletRequest request
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();
        String normalizedEmail = email.trim().toLowerCase();

        if (userRepository.findByEmail(normalizedEmail).isPresent()) {
            flashes.add(new FlashMessage("danger", "Email already exists."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/admin/users";
        }

        User u = new User();
        u.setEmail(normalizedEmail);
        u.setFullName(full_name.trim());
        u.setRole(role);
        u.setPhone(phone != null ? phone.trim() : null);
        u.setDepartmentId(department_id);
        u.setPasswordHash(PasswordUtil.hashPassword(password != null && !password.isBlank() ? password : "Welcome@123"));
        u.setIsActive(true);
        u.setCreatedAt(LocalDateTime.now());
        userRepository.save(u);

        Long currentAdminId = (Long) session.getAttribute("userId");
        auditService.log(currentAdminId, "CREATE_USER", "User", u.getId(), null, null, "Created user " + u.getEmail(), request);

        flashes.add(new FlashMessage("success", "User " + u.getFullName() + " created successfully."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/users";
    }

    @PostMapping("/users/{id}/toggle")
    public String toggleUser(@PathVariable Long id, HttpSession session, HttpServletRequest request) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();
        Long currentAdminId = (Long) session.getAttribute("userId");

        if (id.equals(currentAdminId)) {
            flashes.add(new FlashMessage("danger", "You cannot deactivate your own account."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/admin/users";
        }

        userRepository.findById(id).ifPresent(u -> {
            u.setIsActive(!Boolean.TRUE.equals(u.getIsActive()));
            userRepository.save(u);
            auditService.log(currentAdminId, "TOGGLE_USER", "User", u.getId(), null, null, "Set active=" + u.getIsActive(), request);
            flashes.add(new FlashMessage("success", "User " + u.getFullName() + " " + (u.getIsActive() ? "activated" : "deactivated") + "."));
        });

        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/users";
    }

    @GetMapping("/suppliers")
    public String suppliers(@RequestParam(required = false) String status, HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<Supplier> list = (status != null && !status.isBlank())
            ? supplierRepository.findByStatus(status)
            : supplierRepository.findAll();
        model.addAttribute("suppliers", list);
        model.addAttribute("categories", categoryRepository.findAll());
        model.addAttribute("status_filter", status != null ? status : "");
        return "admin/suppliers";
    }

    @GetMapping("/suppliers/{id}")
    public String supplierDetail(@PathVariable Long id, HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        Supplier s = supplierRepository.findById(id).orElse(null);
        if (s == null) return "redirect:/admin/suppliers";
        model.addAttribute("supplier", s);
        model.addAttribute("po_list", purchaseOrderRepository.findBySupplierIdOrderByCreatedAtDesc(s.getId()));
        model.addAttribute("ratings_list", supplierRatingRepository.findBySupplierId(s.getId()));
        return "admin/supplier_detail";
    }

    @PostMapping("/suppliers/{id}/validate")
    public String validateSupplier(
        @PathVariable Long id,
        @RequestParam String action,
        @RequestParam(required = false) String notes,
        HttpSession session, HttpServletRequest request
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();
        Long adminId = (Long) session.getAttribute("userId");

        supplierRepository.findById(id).ifPresent(s -> {
            if ("approve".equalsIgnoreCase(action)) {
                s.setStatus("Active");
                s.setValidatedAt(LocalDateTime.now());
                s.setValidatedById(adminId);
                if (s.getUserId() != null) {
                    notificationService.notifyUser(s.getUserId(), "Your supplier registration has been approved!", "bi-check-circle-fill", "/supplier/dashboard");
                }
                flashes.add(new FlashMessage("success", s.getCompanyName() + " approved."));
                auditService.log(adminId, "APPROVE_SUPPLIER", "Supplier", s.getId(), null, null, "Approved supplier", request);
            } else if ("reject".equalsIgnoreCase(action)) {
                s.setStatus("Rejected");
                s.setNotes(notes);
                if (s.getUserId() != null) {
                    notificationService.notifyUser(s.getUserId(), "Your supplier registration was rejected: " + notes, "bi-x-circle-fill", "/");
                }
                flashes.add(new FlashMessage("warning", s.getCompanyName() + " rejected."));
                auditService.log(adminId, "REJECT_SUPPLIER", "Supplier", s.getId(), null, null, "Rejected supplier: " + notes, request);
            } else if ("blacklist".equalsIgnoreCase(action)) {
                s.setStatus("Blacklisted");
                flashes.add(new FlashMessage("danger", s.getCompanyName() + " blacklisted."));
                auditService.log(adminId, "BLACKLIST_SUPPLIER", "Supplier", s.getId(), null, null, "Blacklisted supplier", request);
            } else if ("activate".equalsIgnoreCase(action)) {
                s.setStatus("Active");
                flashes.add(new FlashMessage("success", s.getCompanyName() + " re-activated."));
                auditService.log(adminId, "ACTIVATE_SUPPLIER", "Supplier", s.getId(), null, null, "Re-activated supplier", request);
            }
            supplierRepository.save(s);
        });

        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/suppliers/" + id;
    }

    @GetMapping("/departments")
    public String departments(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        model.addAttribute("departments", departmentRepository.findAll());
        model.addAttribute("approvers", userRepository.findByRole("Approver"));
        return "admin/departments";
    }

    @PostMapping("/departments/create")
    public String createDepartment(
        @RequestParam String name,
        @RequestParam String code,
        @RequestParam(defaultValue = "0.0") Double budget,
        @RequestParam(required = false) String description,
        @RequestParam(required = false) Long head_user_id,
        HttpSession session, HttpServletRequest request
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();

        Department d = new Department();
        d.setName(name.trim());
        d.setCode(code.trim().toUpperCase());
        d.setBudget(budget);
        d.setUsedBudget(0.0);
        d.setDescription(description);
        d.setHeadUserId(head_user_id);
        d.setIsActive(true);
        d.setCreatedAt(LocalDateTime.now());
        departmentRepository.save(d);

        Long adminId = (Long) session.getAttribute("userId");
        auditService.log(adminId, "CREATE_DEPT", "Department", d.getId(), null, null, "Created dept " + d.getName(), request);

        flashes.add(new FlashMessage("success", "Department \"" + d.getName() + "\" created."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/departments";
    }

    @GetMapping("/categories")
    public String categories(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        model.addAttribute("categories", categoryRepository.findAll());
        return "admin/categories";
    }

    @PostMapping("/categories/create")
    public String createCategory(
        @RequestParam String name,
        @RequestParam String code,
        @RequestParam(required = false) String description,
        @RequestParam(required = false) Long parent_id,
        HttpSession session, HttpServletRequest request
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();

        Category c = new Category();
        c.setName(name.trim());
        c.setCode(code.trim().toUpperCase());
        c.setDescription(description);
        c.setParentId(parent_id);
        c.setIsActive(true);
        c.setCreatedAt(LocalDateTime.now());
        categoryRepository.save(c);

        Long adminId = (Long) session.getAttribute("userId");
        auditService.log(adminId, "CREATE_CATEGORY", "Category", c.getId(), null, null, "Created category " + c.getName(), request);

        flashes.add(new FlashMessage("success", "Category \"" + c.getName() + "\" created."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/categories";
    }

    @GetMapping("/approval-rules")
    public String approvalRules(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        model.addAttribute("rules", approvalRuleRepository.findAll());
        model.addAttribute("departments", departmentRepository.findAll());
        List<User> approvers = new ArrayList<>(userRepository.findByRole("Approver"));
        approvers.addAll(userRepository.findByRole("Admin"));
        model.addAttribute("approvers", approvers);
        return "admin/approval_rules";
    }

    @PostMapping("/approval-rules/create")
    public String createApprovalRule(
        @RequestParam(defaultValue = "1") Integer level,
        @RequestParam(defaultValue = "0.0") Double min_amount,
        @RequestParam(required = false) Double max_amount,
        @RequestParam(defaultValue = "Approver") String approver_role,
        @RequestParam(required = false) Long department_id,
        @RequestParam(required = false) Long approver_user_id,
        @RequestParam(required = false) String description,
        HttpSession session, HttpServletRequest request
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<FlashMessage> flashes = new ArrayList<>();

        ApprovalRule rule = new ApprovalRule();
        rule.setLevel(level);
        rule.setMinAmount(min_amount);
        rule.setMaxAmount(max_amount);
        rule.setApproverRole(approver_role);
        rule.setDepartmentId(department_id);
        rule.setApproverUserId(approver_user_id);
        rule.setDescription(description);
        rule.setIsActive(true);
        approvalRuleRepository.save(rule);

        Long adminId = (Long) session.getAttribute("userId");
        auditService.log(adminId, "CREATE_APPROVAL_RULE", "ApprovalRule", rule.getId(), null, null, "Created rule level " + level, request);

        flashes.add(new FlashMessage("success", "Approval rule created."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/admin/approval-rules";
    }

    @GetMapping("/workflow-monitor")
    public String workflowMonitor(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<Requisition> pendingPrs = requisitionRepository.findByStatusOrderByCreatedAtDesc("Pending");
        List<Map<String, Object>> overdue = new ArrayList<>();
        LocalDateTime now = LocalDateTime.now();

        for (Requisition pr : pendingPrs) {
            List<Approval> approvals = approvalRepository.findByRequisitionIdOrderByLevelAsc(pr.getId());
            for (Approval a : approvals) {
                if ("Pending".equalsIgnoreCase(a.getStatus()) && a.getDueDate() != null && a.getDueDate().isBefore(now)) {
                    Map<String, Object> map = new HashMap<>();
                    map.put("pr", pr);
                    map.put("approval", a);
                    overdue.add(map);
                }
            }
        }

        model.addAttribute("pending_prs", pendingPrs);
        model.addAttribute("overdue", overdue);
        return "admin/workflow_monitor";
    }

    @GetMapping("/audit-log")
    public String auditLog(
        @RequestParam(defaultValue = "1") int page,
        @RequestParam(required = false) String action,
        @RequestParam(required = false) Long user_id,
        HttpSession session, Model model
    ) {
        if (!checkAdmin(session)) return "redirect:/auth/login";

        PageRequest pr = PageRequest.of(Math.max(0, page - 1), 50);
        org.springframework.data.domain.Page<AuditLog> p;

        if (action != null && !action.isBlank()) {
            p = auditLogRepository.findByActionContainingIgnoreCaseOrderByTimestampDesc(action.trim(), pr);
        } else if (user_id != null) {
            p = auditLogRepository.findByUserIdOrderByTimestampDesc(user_id, pr);
        } else {
            p = auditLogRepository.findAllByOrderByTimestampDesc(pr);
        }

        model.addAttribute("logs", new PageWrapper<>(p));
        model.addAttribute("users", userRepository.findAll());
        model.addAttribute("action_filter", action != null ? action : "");
        model.addAttribute("user_filter", user_id != null ? user_id.toString() : "");
        return "admin/audit_log";
    }

    @GetMapping("/messages")
    public String messages(HttpSession session, Model model) {
        if (!checkAdmin(session)) return "redirect:/auth/login";
        List<ContactMessage> msgs = contactMessageRepository.findAllByOrderByCreatedAtDesc();
        for (ContactMessage m : msgs) {
            m.setIsRead(true);
            contactMessageRepository.save(m);
        }
        model.addAttribute("messages", msgs);
        return "admin/messages";
    }
}
