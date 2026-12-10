package com.procuresphere.model;

import jakarta.persistence.*;

@Entity
@Table(name = "requisition_items")
public class RequisitionItem {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "requisition_id", nullable = false)
    private Long requisitionId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "requisition_id", insertable = false, updatable = false)
    private Requisition requisition;

    @Column(name = "item_name", nullable = false)
    private String itemName;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column(name = "category_id")
    private Long categoryId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "category_id", insertable = false, updatable = false)
    private Category category;

    @Column(nullable = false)
    private Double quantity = 1.0;

    private String unit = "Units";

    @Column(name = "unit_price", nullable = false)
    private Double unitPrice = 0.0;

    @Column(columnDefinition = "TEXT")
    private String justification;

    @Column(name = "preferred_supplier_id")
    private Long preferredSupplierId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "preferred_supplier_id", insertable = false, updatable = false)
    private Supplier preferredSupplier;

    public RequisitionItem() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getRequisitionId() { return requisitionId; }
    public void setRequisitionId(Long requisitionId) { this.requisitionId = requisitionId; }

    public Requisition getRequisition() { return requisition; }
    public void setRequisition(Requisition requisition) { this.requisition = requisition; }

    public String getItemName() { return itemName; }
    public void setItemName(String itemName) { this.itemName = itemName; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public Long getCategoryId() { return categoryId; }
    public void setCategoryId(Long categoryId) { this.categoryId = categoryId; }

    public Category getCategory() { return category; }
    public void setCategory(Category category) { this.category = category; }

    public Double getQuantity() { return quantity != null ? quantity : 1.0; }
    public void setQuantity(Double quantity) { this.quantity = quantity; }

    public String getUnit() { return unit; }
    public void setUnit(String unit) { this.unit = unit; }

    public Double getUnitPrice() { return unitPrice != null ? unitPrice : 0.0; }
    public void setUnitPrice(Double unitPrice) { this.unitPrice = unitPrice; }

    public String getJustification() { return justification; }
    public void setJustification(String justification) { this.justification = justification; }

    public Long getPreferredSupplierId() { return preferredSupplierId; }
    public void setPreferredSupplierId(Long preferredSupplierId) { this.preferredSupplierId = preferredSupplierId; }

    public Supplier getPreferredSupplier() { return preferredSupplier; }
    public void setPreferredSupplier(Supplier preferredSupplier) { this.preferredSupplier = preferredSupplier; }

    public Double getTotalPrice() {
        return getQuantity() * getUnitPrice();
    }

    // Template compatibility helpers
    public Long getRequisition_id() { return requisitionId; }
    public String getItem_name() { return itemName; }
    public Long getCategory_id() { return categoryId; }
    public Double getUnit_price() { return getUnitPrice(); }
    public Double getTotal_price() { return getTotalPrice(); }
    public Long getPreferred_supplier_id() { return preferredSupplierId; }
    public Supplier getPreferred_supplier() { return preferredSupplier; }
}
