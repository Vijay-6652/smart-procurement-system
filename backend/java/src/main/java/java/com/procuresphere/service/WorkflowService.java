package com.procuresphere.service;

import com.procuresphere.model.*;
import com.procuresphere.repository.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.*;

@Service
public class WorkflowService {

    @Autowired
    private ApprovalRuleRepository approvalRuleRepository;

    @Autowired
    private ApprovalRepository approvalRepository;

    @Autowired
    private RequisitionRepository requisitionRepository;

    @Autowired
    private NotificationService notificationService;

    public List<ApprovalRule> getApprovalChain(Requisition requisition) {
        Double amount = requisition.getTotalAmount();
        Long deptId = requisition.getDepartmentId();

        List<ApprovalRule> activeRules = approvalRuleRepository.findByIsActiveTrueOrderByLevelAsc();
        Map<Integer, ApprovalRule> seenLevels = new TreeMap<>();

        for (ApprovalRule rule : activeRules) {
            double min = rule.getMinAmount() != null ? rule.getMinAmount() : 0.0;
            Double max = rule.getMaxAmount();
            boolean amountMatches = amount >= min && (max == null || amount <= max);
            boolean deptMatches = (rule.getDepartmentId() == null) || (deptId != null && deptId.equals(rule.getDepartmentId()));

            if (amountMatches && deptMatches) {
                if (!seenLevels.containsKey(rule.getLevel()) || rule.getDepartmentId() != null) {
                    seenLevels.put(rule.getLevel(), rule);
                }
            }
        }

        return new ArrayList<>(seenLevels.values());
    }

    @Transactional
    public List<Approval> createApprovalChain(Requisition requisition) {
        List<ApprovalRule> chain = getApprovalChain(requisition);
        List<Approval> approvals = new ArrayList<>();
        LocalDateTime due = LocalDateTime.now().plusDays(3);

        for (ApprovalRule rule : chain) {
            Approval a = new Approval();
            a.setRequisitionId(requisition.getId());
            a.setApproverId(rule.getApproverUserId());
            a.setLevel(rule.getLevel());
            a.setApproverRole(rule.getApproverRole());
            a.setStatus(rule.getLevel() == 1 ? "Pending" : "Waiting");
            a.setDueDate(due);
            a.setCreatedAt(LocalDateTime.now());
            approvals.add(approvalRepository.save(a));
        }

        if (approvals.isEmpty()) {
            requisition.setStatus("Approved");
        } else {
            requisition.setStatus("Pending");
            requisition.setCurrentApprovalLevel(1);

            // Notify level 1 approver if user id is specified
            Approval first = approvals.get(0);
            if (first.getApproverId() != null) {
                notificationService.notifyUser(
                    first.getApproverId(),
                    "PR " + requisition.getPrNumber() + " requires your approval (Level 1)",
                    "bi-check-circle",
                    "/approver/inbox"
                );
            }
        }
        requisitionRepository.save(requisition);
        return approvals;
    }

    @Transactional
    public void processApprovalAction(Approval approval, String action, String comments, User actor) {
        Requisition req = requisitionRepository.findById(approval.getRequisitionId()).orElse(null);
        if (req == null) return;

        LocalDateTime now = LocalDateTime.now();
        approval.setActedAt(now);
        approval.setComments(comments);
        approval.setApproverId(actor.getId());

        if ("approve".equalsIgnoreCase(action)) {
            approval.setStatus("Approved");
            approvalRepository.save(approval);

            int nextLevel = approval.getLevel() + 1;
            List<Approval> reqApprovals = approvalRepository.findByRequisitionIdOrderByLevelAsc(req.getId());
            Optional<Approval> nextApprOpt = reqApprovals.stream()
                .filter(a -> a.getLevel() == nextLevel)
                .findFirst();

            if (nextApprOpt.isPresent()) {
                Approval nextApproval = nextApprOpt.get();
                nextApproval.setStatus("Pending");
                approvalRepository.save(nextApproval);

                req.setCurrentApprovalLevel(nextLevel);
                requisitionRepository.save(req);

                if (nextApproval.getApproverId() != null) {
                    notificationService.notifyUser(
                        nextApproval.getApproverId(),
                        "PR " + req.getPrNumber() + " requires your approval (Level " + nextLevel + ")",
                        "bi-check-circle",
                        "/approver/inbox"
                    );
                }
            } else {
                // Fully approved
                req.setStatus("Approved");
                requisitionRepository.save(req);

                notificationService.notifyUser(
                    req.getRequesterId(),
                    "Your PR " + req.getPrNumber() + " has been fully approved!",
                    "bi-check-circle-fill",
                    "/department/pr/" + req.getId()
                );
            }
        } else if ("reject".equalsIgnoreCase(action)) {
            approval.setStatus("Rejected");
            approvalRepository.save(approval);

            req.setStatus("Rejected");
            req.setRejectionReason(comments);
            requisitionRepository.save(req);

            List<Approval> reqApprovals = approvalRepository.findByRequisitionIdOrderByLevelAsc(req.getId());
            for (Approval a : reqApprovals) {
                if (("Pending".equalsIgnoreCase(a.getStatus()) || "Waiting".equalsIgnoreCase(a.getStatus())) && !a.getId().equals(approval.getId())) {
                    a.setStatus("Cancelled");
                    approvalRepository.save(a);
                }
            }

            notificationService.notifyUser(
                req.getRequesterId(),
                "Your PR " + req.getPrNumber() + " was rejected by " + actor.getFullName() + ".",
                "bi-x-circle-fill",
                "/department/pr/" + req.getId()
            );
        } else if ("send_back".equalsIgnoreCase(action)) {
            approval.setStatus("Sent Back");
            approvalRepository.save(approval);

            req.setStatus("Draft");
            req.setCurrentApprovalLevel(0);
            requisitionRepository.save(req);

            List<Approval> reqApprovals = approvalRepository.findByRequisitionIdOrderByLevelAsc(req.getId());
            for (Approval a : reqApprovals) {
                a.setStatus(a.getLevel() == 1 ? "Pending" : "Waiting");
                a.setActedAt(null);
                approvalRepository.save(a);
            }

            notificationService.notifyUser(
                req.getRequesterId(),
                "Your PR " + req.getPrNumber() + " was sent back for revision by " + actor.getFullName() + ".",
                "bi-arrow-return-left",
                "/department/pr/" + req.getId()
            );
        }
    }
}
