package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.Approval;
import com.procuresphere.model.User;
import com.procuresphere.repository.ApprovalRepository;
import com.procuresphere.repository.UserRepository;
import com.procuresphere.service.AuditService;
import com.procuresphere.service.WorkflowService;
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
@RequestMapping("/approver")
public class ApproverController {

    @Autowired private ApprovalRepository approvalRepository;
    @Autowired private UserRepository userRepository;
    @Autowired private WorkflowService workflowService;
    @Autowired private AuditService auditService;

    private Long getUserId(HttpSession session) {
        return (Long) session.getAttribute("userId");
    }

    @GetMapping("/dashboard")
    public String dashboard(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<Approval> pending = approvalRepository.findByApproverIdAndStatus(userId, "Pending");
        if (pending.isEmpty()) {
            pending = approvalRepository.findByStatus("Pending");
        }

        long approvedMonth = 0;
        long rejectedMonth = 0;
        for (Approval a : approvalRepository.findAll()) {
            if ("Approved".equalsIgnoreCase(a.getStatus())) approvedMonth++;
            if ("Rejected".equalsIgnoreCase(a.getStatus())) rejectedMonth++;
        }

        model.addAttribute("pending_approvals", pending);
        model.addAttribute("approved_this_month", approvedMonth);
        model.addAttribute("rejected_this_month", rejectedMonth);
        model.addAttribute("avg_turnaround", 4.5);

        return "approver/dashboard";
    }

    @GetMapping("/inbox")
    public String inbox(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<Approval> pending = approvalRepository.findByApproverIdAndStatus(userId, "Pending");
        if (pending.isEmpty()) {
            pending = approvalRepository.findByStatus("Pending");
        }

        model.addAttribute("pending_approvals", pending);
        return "approver/inbox";
    }

    @GetMapping("/review/{id}")
    public String reviewApproval(@PathVariable Long id, HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        Approval a = approvalRepository.findById(id).orElse(null);
        if (a == null) return "redirect:/approver/inbox";

        model.addAttribute("approval", a);
        model.addAttribute("pr", a.getRequisition());
        return "approver/review_approval";
    }

    @PostMapping("/review/{id}")
    public String handleApprovalAction(
        @PathVariable Long id,
        @RequestParam String action,
        @RequestParam(required = false) String comments,
        HttpSession session, HttpServletRequest request
    ) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        User user = userRepository.findById(userId).orElse(null);
        if (user == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();
        Approval a = approvalRepository.findById(id).orElse(null);
        if (a == null) return "redirect:/approver/inbox";

        workflowService.processApprovalAction(a, action, comments != null ? comments.trim() : "", user);
        auditService.log(userId, "APPROVAL_" + action.toUpperCase(), "Approval", a.getId(), null, null, "Action " + action + " on approval", request);

        flashes.add(new FlashMessage("success", "Approval record " + action + "d successfully."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/approver/inbox";
    }

    @GetMapping("/history")
    public String history(HttpSession session, Model model) {
        Long userId = getUserId(session);
        if (userId == null) return "redirect:/auth/login";

        List<Approval> acted = approvalRepository.findAll().stream()
            .filter(a -> !"Pending".equalsIgnoreCase(a.getStatus()) && !"Waiting".equalsIgnoreCase(a.getStatus()))
            .toList();

        model.addAttribute("history", acted);
        return "approver/history";
    }
}
