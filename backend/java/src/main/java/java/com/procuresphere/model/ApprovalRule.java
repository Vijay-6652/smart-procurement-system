package com.procuresphere.model;

import jakarta.persistence.*;

@Entity
@Table(name = "approval_rules")
public class ApprovalRule {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "department_id")
    private Long departmentId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "department_id", insertable = false, updatable = false)
    private Department department;

    @Column(name = "min_amount")
    private Double minAmount = 0.0;

    @Column(name = "max_amount")
    private Double maxAmount;

    @Column(nullable = false)
    private Integer level;

    @Column(name = "approver_role", nullable = false)
    private String approverRole;

    @Column(name = "approver_user_id")
    private Long approverUserId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "approver_user_id", insertable = false, updatable = false)
    private User approverUser;

    private String description;

    @Column(name = "is_active")
    private Boolean isActive = true;

    public ApprovalRule() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getDepartmentId() { return departmentId; }
    public void setDepartmentId(Long departmentId) { this.departmentId = departmentId; }

    public Department getDepartment() { return department; }
    public void setDepartment(Department department) { this.department = department; }

    public Double getMinAmount() { return minAmount != null ? minAmount : 0.0; }
    public void setMinAmount(Double minAmount) { this.minAmount = minAmount; }

    public Double getMaxAmount() { return maxAmount; }
    public void setMaxAmount(Double maxAmount) { this.maxAmount = maxAmount; }

    public Integer getLevel() { return level; }
    public void setLevel(Integer level) { this.level = level; }

    public String getApproverRole() { return approverRole; }
    public void setApproverRole(String approverRole) { this.approverRole = approverRole; }

    public Long getApproverUserId() { return approverUserId; }
    public void setApproverUserId(Long approverUserId) { this.approverUserId = approverUserId; }

    public User getApproverUser() { return approverUser; }
    public void setApproverUser(User approverUser) { this.approverUser = approverUser; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

    // Template compatibility helpers
    public Long getDepartment_id() { return departmentId; }
    public Double getMin_amount() { return getMinAmount(); }
    public Double getMax_amount() { return getMaxAmount(); }
    public String getApprover_role() { return approverRole; }
    public Long getApprover_user_id() { return approverUserId; }
    public Boolean getIs_active() { return isActive; }
}
