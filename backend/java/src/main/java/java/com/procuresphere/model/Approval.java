package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "approvals")
public class Approval {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "requisition_id", nullable = false)
    private Long requisitionId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "requisition_id", insertable = false, updatable = false)
    private Requisition requisition;

    @Column(name = "approver_id")
    private Long approverId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "approver_id", insertable = false, updatable = false)
    private User approver;

    @Column(nullable = false)
    private Integer level;

    @Column(name = "approver_role", nullable = false)
    private String approverRole;

    private String status = "Pending"; // Pending, Approved, Rejected, Sent Back

    @Column(columnDefinition = "TEXT")
    private String comments;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();

    @Column(name = "acted_at")
    private LocalDateTime actedAt;

    @Column(name = "due_date")
    private LocalDateTime dueDate;

    public Approval() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getRequisitionId() { return requisitionId; }
    public void setRequisitionId(Long requisitionId) { this.requisitionId = requisitionId; }

    public Requisition getRequisition() { return requisition; }
    public void setRequisition(Requisition requisition) { this.requisition = requisition; }

    public Long getApproverId() { return approverId; }
    public void setApproverId(Long approverId) { this.approverId = approverId; }

    public User getApprover() { return approver; }
    public void setApprover(User approver) { this.approver = approver; }

    public Integer getLevel() { return level; }
    public void setLevel(Integer level) { this.level = level; }

    public String getApproverRole() { return approverRole; }
    public void setApproverRole(String approverRole) { this.approverRole = approverRole; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }

    public String getComments() { return comments; }
    public void setComments(String comments) { this.comments = comments; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public LocalDateTime getActedAt() { return actedAt; }
    public void setActedAt(LocalDateTime actedAt) { this.actedAt = actedAt; }

    public LocalDateTime getDueDate() { return dueDate; }
    public void setDueDate(LocalDateTime dueDate) { this.dueDate = dueDate; }

    // Template compatibility helpers
    public Long getRequisition_id() { return requisitionId; }
    public Long getApprover_id() { return approverId; }
    public String getApprover_role() { return approverRole; }
    public LocalDateTime getCreated_at() { return createdAt; }
    public LocalDateTime getActed_at() { return actedAt; }
    public LocalDateTime getDue_date() { return dueDate; }
}
