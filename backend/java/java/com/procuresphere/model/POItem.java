package com.procuresphere.model;

import jakarta.persistence.*;

@Entity
@Table(name = "po_items")
public class POItem {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "po_id", nullable = false)
    private Long poId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "po_id", insertable = false, updatable = false)
    private PurchaseOrder purchaseOrder;

    @Column(name = "item_name", nullable = false)
    private String itemName;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column(nullable = false)
    private Double quantity = 1.0;

    private String unit = "Units";

    @Column(name = "unit_price", nullable = false)
    private Double unitPrice = 0.0;

    @Column(name = "delivered_quantity")
    private Double deliveredQuantity = 0.0;

    public POItem() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getPoId() { return poId; }
    public void setPoId(Long poId) { this.poId = poId; }

    public PurchaseOrder getPurchaseOrder() { return purchaseOrder; }
    public void setPurchaseOrder(PurchaseOrder purchaseOrder) { this.purchaseOrder = purchaseOrder; }

    public String getItemName() { return itemName; }
    public void setItemName(String itemName) { this.itemName = itemName; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public Double getQuantity() { return quantity != null ? quantity : 1.0; }
    public void setQuantity(Double quantity) { this.quantity = quantity; }

    public String getUnit() { return unit; }
    public void setUnit(String unit) { this.unit = unit; }

    public Double getUnitPrice() { return unitPrice != null ? unitPrice : 0.0; }
    public void setUnitPrice(Double unitPrice) { this.unitPrice = unitPrice; }

    public Double getDeliveredQuantity() { return deliveredQuantity != null ? deliveredQuantity : 0.0; }
    public void setDeliveredQuantity(Double deliveredQuantity) { this.deliveredQuantity = deliveredQuantity; }

    public Double getTotalPrice() {
        return getQuantity() * getUnitPrice();
    }

    public Double getFulfillmentPct() {
        if (getQuantity() == 0) return 0.0;
        return Math.round((getDeliveredQuantity() / getQuantity()) * 1000.0) / 10.0;
    }

    // Template compatibility helpers
    public Long getPo_id() { return poId; }
    public String getItem_name() { return itemName; }
    public Double getUnit_price() { return getUnitPrice(); }
    public Double getTotal_price() { return getTotalPrice(); }
    public Double getDelivered_quantity() { return getDeliveredQuantity(); }
    public Double getFulfillment_pct() { return getFulfillmentPct(); }
}
