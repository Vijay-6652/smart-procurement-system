package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "departments")
public class Department {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String name;

    @Column(nullable = false, unique = true)
    private String code;

    private Double budget = 0.0;

    @Column(name = "used_budget")
    private Double usedBudget = 0.0;

    @Column(name = "head_user_id")
    private Long headUserId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "head_user_id", insertable = false, updatable = false)
    private User head;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column(name = "is_active")
    private Boolean isActive = true;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();

    public Department() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getName() { return name; }
    public void setName(String name) { this.name = name; }

    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }

    public Double getBudget() { return budget != null ? budget : 0.0; }
    public void setBudget(Double budget) { this.budget = budget; }

    public Double getUsedBudget() { return usedBudget != null ? usedBudget : 0.0; }
    public void setUsedBudget(Double usedBudget) { this.usedBudget = usedBudget; }

    public Long getHeadUserId() { return headUserId; }
    public void setHeadUserId(Long headUserId) { this.headUserId = headUserId; }

    public User getHead() { return head; }
    public void setHead(User head) { this.head = head; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public Double getRemainingBudget() {
        return getBudget() - getUsedBudget();
    }

    public Double getBudgetUtilizationPct() {
        if (getBudget() == 0) return 0.0;
        return Math.round((getUsedBudget() / getBudget()) * 1000.0) / 10.0;
    }

    // Template compatibility helpers
    public Double getUsed_budget() { return usedBudget; }
    public Double getTotal_budget() { return budget; }
    public Double getRemaining_budget() { return getRemainingBudget(); }
    public Double getBudget_utilization_pct() { return getBudgetUtilizationPct(); }
    public Long getHead_user_id() { return headUserId; }
    public Boolean getIs_active() { return isActive; }
    public LocalDateTime getCreated_at() { return createdAt; }
}
