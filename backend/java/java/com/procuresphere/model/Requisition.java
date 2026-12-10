package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "requisitions")
public class Requisition {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "pr_number", nullable = false, unique = true)
    private String prNumber;

    @Column(name = "department_id", nullable = false)
    private Long departmentId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "department_id", insertable = false, updatable = false)
    private Department department;

    @Column(name = "requester_id", nullable = false)
    private Long requesterId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "requester_id", insertable = false, updatable = false)
    private User requester;

    @Column(nullable = false)
    private String status = "Draft"; // Draft, Pending, Approved, Rejected, Cancelled, Ordered

    @Column(name = "total_amount")
    private Double totalAmount = 0.0;

    private String urgency = "Normal";

    @Column(columnDefinition = "TEXT")
    private String notes;

    @Column(name = "required_by")
    private LocalDate requiredBy;

    @Column(name = "current_approval_level")
    private Integer currentApprovalLevel = 0;

    @Column(name = "rejection_reason", columnDefinition = "TEXT")
    private String rejectionReason;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();

    @Column(name = "updated_at")
    private LocalDateTime updatedAt = LocalDateTime.now();

    @Column(name = "submitted_at")
    private LocalDateTime submittedAt;

    @OneToMany(mappedBy = "requisition", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    private List<RequisitionItem> items = new ArrayList<>();

    @OneToMany(mappedBy = "requisition", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    @OrderBy("level ASC")
    private List<Approval> approvals = new ArrayList<>();

    public Requisition() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getPrNumber() { return prNumber; }
    public void setPrNumber(String prNumber) { this.prNumber = prNumber; }

    public Long getDepartmentId() { return departmentId; }
    public void setDepartmentId(Long departmentId) { this.departmentId = departmentId; }

    public Department getDepartment() { return department; }
    public void setDepartment(Department department) { this.department = department; }

    public Long getRequesterId() { return requesterId; }
    public void setRequesterId(Long requesterId) { this.requesterId = requesterId; }

    public User getRequester() { return requester; }
    public void setRequester(User requester) { this.requester = requester; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }

    public Double getTotalAmount() { return totalAmount != null ? totalAmount : 0.0; }
    public void setTotalAmount(Double totalAmount) { this.totalAmount = totalAmount; }

    public String getUrgency() { return urgency; }
    public void setUrgency(String urgency) { this.urgency = urgency; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

    public LocalDate getRequiredBy() { return requiredBy; }
    public void setRequiredBy(LocalDate requiredBy) { this.requiredBy = requiredBy; }

    public Integer getCurrentApprovalLevel() { return currentApprovalLevel != null ? currentApprovalLevel : 0; }
    public void setCurrentApprovalLevel(Integer currentApprovalLevel) { this.currentApprovalLevel = currentApprovalLevel; }

    public String getRejectionReason() { return rejectionReason; }
    public void setRejectionReason(String rejectionReason) { this.rejectionReason = rejectionReason; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public LocalDateTime getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }

    public LocalDateTime getSubmittedAt() { return submittedAt; }
    public void setSubmittedAt(LocalDateTime submittedAt) { this.submittedAt = submittedAt; }

    public List<RequisitionItem> getItems() { return items; }
    public void setItems(List<RequisitionItem> items) { this.items = items; }

    public List<Approval> getApprovals() { return approvals; }
    public void setApprovals(List<Approval> approvals) { this.approvals = approvals; }

    // Template compatibility helpers
    public String getPr_number() { return prNumber; }
    public Long getDepartment_id() { return departmentId; }
    public Long getRequester_id() { return requesterId; }
    public Double getTotal_amount() { return getTotalAmount(); }
    public LocalDate getRequired_by() { return requiredBy; }
    public Integer getCurrent_approval_level() { return getCurrentApprovalLevel(); }
    public String getRejection_reason() { return rejectionReason; }
    public LocalDateTime getCreated_at() { return createdAt; }
    public LocalDateTime getUpdated_at() { return updatedAt; }
    public LocalDateTime getSubmitted_at() { return submittedAt; }
}
