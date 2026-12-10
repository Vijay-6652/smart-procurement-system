package com.procuresphere.controller;

import com.procuresphere.model.*;
import com.procuresphere.repository.*;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.time.LocalDate;
import java.util.*;

@Controller
@RequestMapping("/reports")
public class ReportsController {

    @Autowired private PurchaseOrderRepository purchaseOrderRepository;
    @Autowired private RequisitionRepository requisitionRepository;
    @Autowired private DepartmentRepository departmentRepository;
    @Autowired private CategoryRepository categoryRepository;
    @Autowired private SupplierRepository supplierRepository;
    @Autowired private ApprovalRepository approvalRepository;

    private boolean checkAuthorized(HttpSession session) {
        Object role = session.getAttribute("userRole");
        return role != null && ("Admin".equalsIgnoreCase(role.toString()) || "Procurement Officer".equalsIgnoreCase(role.toString()));
    }

    @GetMapping("")
    public String reportsRoot() {
        return "redirect:/reports/index";
    }

    @GetMapping("/index")
    public String index(HttpSession session) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";
        return "reports/index";
    }

    @GetMapping("/spend-analysis")
    public String spendAnalysis(
        @RequestParam(required = false) Long dept_id,
        @RequestParam(required = false) Long cat_id,
        @RequestParam(required = false) String date_from,
        @RequestParam(required = false) String date_to,
        HttpSession session, Model model
    ) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";

        List<PurchaseOrder> pos = purchaseOrderRepository.findAll().stream()
            .filter(p -> !"Cancelled".equalsIgnoreCase(p.getStatus()))
            .toList();

        double totalSpend = 0.0;
        for (PurchaseOrder p : pos) {
            if (p.getTotalAmount() != null) totalSpend += p.getTotalAmount();
        }

        Map<String, Double> deptSpendMap = new HashMap<>();
        Map<String, Double> monthlySpendMap = new HashMap<>();

        for (PurchaseOrder p : pos) {
            if (p.getRequisitionId() != null) {
                requisitionRepository.findById(p.getRequisitionId()).ifPresent(req -> {
                    if (req.getDepartment() != null) {
                        String dName = req.getDepartment().getName();
                        deptSpendMap.put(dName, deptSpendMap.getOrDefault(dName, 0.0) + (p.getTotalAmount() != null ? p.getTotalAmount() : 0.0));
                    }
                });
            }
            if (p.getCreatedAt() != null) {
                String m = String.format("%04d-%02d", p.getCreatedAt().getYear(), p.getCreatedAt().getMonthValue());
                monthlySpendMap.put(m, monthlySpendMap.getOrDefault(m, 0.0) + (p.getTotalAmount() != null ? p.getTotalAmount() : 0.0));
            }
        }

        List<Map<String, Object>> deptSpendList = new ArrayList<>();
        for (Map.Entry<String, Double> e : deptSpendMap.entrySet()) {
            Map<String, Object> map = new HashMap<>();
            map.put("name", e.getKey());
            map.put("amt", e.getValue());
            deptSpendList.add(map);
        }

        List<Map<String, Object>> monthlySpendList = new ArrayList<>();
        for (Map.Entry<String, Double> e : monthlySpendMap.entrySet()) {
            Map<String, Object> map = new HashMap<>();
            map.put("m", e.getKey());
            map.put("total", e.getValue());
            monthlySpendList.add(map);
        }

        model.addAttribute("pos", pos);
        model.addAttribute("total_spend", totalSpend);
        model.addAttribute("dept_spend", deptSpendList);
        model.addAttribute("monthly_spend", monthlySpendList);
        model.addAttribute("departments", departmentRepository.findAll());
        model.addAttribute("categories", categoryRepository.findAll());
        model.addAttribute("dept_id", dept_id != null ? dept_id.toString() : "");
        model.addAttribute("date_from", date_from != null ? date_from : "");
        model.addAttribute("date_to", date_to != null ? date_to : "");

        return "reports/spend_analysis";
    }

    @GetMapping("/budget-utilization")
    public String budgetUtilization(HttpSession session, Model model) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";

        List<Department> depts = departmentRepository.findAll();
        double totalBudget = 0.0;
        double totalUsed = 0.0;
        for (Department d : depts) {
            totalBudget += d.getBudget();
            totalUsed += d.getUsedBudget();
        }

        model.addAttribute("departments", depts);
        model.addAttribute("total_budget", totalBudget);
        model.addAttribute("total_used", totalUsed);
        return "reports/budget_utilization";
    }

    @GetMapping("/po-status")
    public String poStatus(HttpSession session, Model model) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";
        List<PurchaseOrder> pos = purchaseOrderRepository.findAllByOrderByCreatedAtDesc();

        Map<String, Long> statusCounts = new HashMap<>();
        for (PurchaseOrder p : pos) {
            String s = p.getStatus() != null ? p.getStatus() : "Created";
            statusCounts.put(s, statusCounts.getOrDefault(s, 0L) + 1);
        }

        model.addAttribute("pos", pos);
        model.addAttribute("status_counts", statusCounts);
        return "reports/po_status";
    }

    @GetMapping("/pending-approvals")
    public String pendingApprovals(HttpSession session, Model model) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";
        List<Requisition> pendingPrs = requisitionRepository.findByStatusOrderByCreatedAtDesc("Pending");
        model.addAttribute("pending_prs", pendingPrs);
        return "reports/pending_approvals";
    }

    @GetMapping("/supplier-performance")
    public String supplierPerformance(HttpSession session, Model model) {
        if (!checkAuthorized(session)) return "redirect:/auth/login";
        model.addAttribute("suppliers", supplierRepository.findAll());
        return "reports/supplier_performance";
    }
}
