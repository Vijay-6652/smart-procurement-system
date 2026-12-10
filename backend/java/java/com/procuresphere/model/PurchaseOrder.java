package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "purchase_orders")
public class PurchaseOrder {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "po_number", nullable = false, unique = true)
    private String poNumber;

    @Column(name = "requisition_id")
    private Long requisitionId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "requisition_id", insertable = false, updatable = false)
    private Requisition requisition;

    @Column(name = "supplier_id", nullable = false)
    private Long supplierId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "supplier_id", insertable = false, updatable = false)
    private Supplier supplier;

    @Column(name = "officer_id", nullable = false)
    private Long officerId;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "officer_id", insertable = false, updatable = false)
    private User officer;

    @Column(nullable = false)
    private String status = "Created"; // Created, Sent to Supplier, Acknowledged, Partially Delivered, Delivered, Invoiced, Closed, Cancelled

    @Column(name = "delivery_date")
    private LocalDate deliveryDate;

    @Column(name = "delivery_address", columnDefinition = "TEXT")
    private String deliveryAddress;

    @Column(columnDefinition = "TEXT")
    private String terms;

    @Column(name = "total_amount")
    private Double totalAmount = 0.0;

    @Column(name = "tax_amount")
    private Double taxAmount = 0.0;

    @Column(name = "discount_amount")
    private Double discountAmount = 0.0;

    @Column(columnDefinition = "TEXT")
    private String notes;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();

    @Column(name = "updated_at")
    private LocalDateTime updatedAt = LocalDateTime.now();

    @Column(name = "acknowledged_at")
    private LocalDateTime acknowledgedAt;

    @Column(name = "delivered_at")
    private LocalDateTime deliveredAt;

    @OneToMany(mappedBy = "purchaseOrder", cascade = CascadeType.ALL, fetch = FetchType.LAZY)
    private List<POItem> items = new ArrayList<>();

    public PurchaseOrder() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getPoNumber() { return poNumber; }
    public void setPoNumber(String poNumber) { this.poNumber = poNumber; }

    public Long getRequisitionId() { return requisitionId; }
    public void setRequisitionId(Long requisitionId) { this.requisitionId = requisitionId; }

    public Requisition getRequisition() { return requisition; }
    public void setRequisition(Requisition requisition) { this.requisition = requisition; }

    public Long getSupplierId() { return supplierId; }
    public void setSupplierId(Long supplierId) { this.supplierId = supplierId; }

    public Supplier getSupplier() { return supplier; }
    public void setSupplier(Supplier supplier) { this.supplier = supplier; }

    public Long getOfficerId() { return officerId; }
    public void setOfficerId(Long officerId) { this.officerId = officerId; }

    public User getOfficer() { return officer; }
    public void setOfficer(User officer) { this.officer = officer; }

    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }

    public LocalDate getDeliveryDate() { return deliveryDate; }
    public void setDeliveryDate(LocalDate deliveryDate) { this.deliveryDate = deliveryDate; }

    public String getDeliveryAddress() { return deliveryAddress; }
    public void setDeliveryAddress(String deliveryAddress) { this.deliveryAddress = deliveryAddress; }

    public String getTerms() { return terms; }
    public void setTerms(String terms) { this.terms = terms; }

    public Double getTotalAmount() { return totalAmount != null ? totalAmount : 0.0; }
    public void setTotalAmount(Double totalAmount) { this.totalAmount = totalAmount; }

    public Double getTaxAmount() { return taxAmount != null ? taxAmount : 0.0; }
    public void setTaxAmount(Double taxAmount) { this.taxAmount = taxAmount; }

    public Double getDiscountAmount() { return discountAmount != null ? discountAmount : 0.0; }
    public void setDiscountAmount(Double discountAmount) { this.discountAmount = discountAmount; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public LocalDateTime getUpdatedAt() { return updatedAt; }
    public void setUpdatedAt(LocalDateTime updatedAt) { this.updatedAt = updatedAt; }

    public LocalDateTime getAcknowledgedAt() { return acknowledgedAt; }
    public void setAcknowledgedAt(LocalDateTime acknowledgedAt) { this.acknowledgedAt = acknowledgedAt; }

    public LocalDateTime getDeliveredAt() { return deliveredAt; }
    public void setDeliveredAt(LocalDateTime deliveredAt) { this.deliveredAt = deliveredAt; }

    public List<POItem> getItems() { return items; }
    public void setItems(List<POItem> items) { this.items = items; }

    public Double getNetAmount() {
        return getTotalAmount() + getTaxAmount() - getDiscountAmount();
    }

    // Template compatibility helpers
    public String getPo_number() { return poNumber; }
    public Long getRequisition_id() { return requisitionId; }
    public Long getSupplier_id() { return supplierId; }
    public Long getOfficer_id() { return officerId; }
    public Double getTotal_amount() { return getTotalAmount(); }
    public Double getTax_amount() { return getTaxAmount(); }
    public Double getDiscount_amount() { return getDiscountAmount(); }
    public Double getNet_amount() { return getNetAmount(); }
    public LocalDate getDelivery_date() { return deliveryDate; }
    public String getDelivery_address() { return deliveryAddress; }
    public LocalDateTime getCreated_at() { return createdAt; }
    public LocalDateTime getAcknowledged_at() { return acknowledgedAt; }
    public LocalDateTime getDelivered_at() { return deliveredAt; }

    @Transient
    private List<GoodsReceipt> goodsReceipts = new java.util.ArrayList<>();

    @Transient
    private List<Invoice> invoices = new java.util.ArrayList<>();

    public List<GoodsReceipt> getGoodsReceipts() { return goodsReceipts != null ? goodsReceipts : java.util.Collections.emptyList(); }
    public void setGoodsReceipts(List<GoodsReceipt> goodsReceipts) { this.goodsReceipts = goodsReceipts; }
    public List<GoodsReceipt> getGoods_receipts() { return getGoodsReceipts(); }

    public List<Invoice> getInvoices() { return invoices != null ? invoices : java.util.Collections.emptyList(); }
    public void setInvoices(List<Invoice> invoices) { this.invoices = invoices; }
}
