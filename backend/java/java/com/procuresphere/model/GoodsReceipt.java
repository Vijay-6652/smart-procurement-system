package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "goods_receipts")
public class GoodsReceipt {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "po_id", nullable = false)
    private Long poId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "po_id", insertable = false, updatable = false)
    private PurchaseOrder purchaseOrder;

    @Column(name = "received_by_id")
    private Long receivedById;

    @ManyToOne(fetch = FetchType.EAGER)
    @JoinColumn(name = "received_by_id", insertable = false, updatable = false)
    private User receivedBy;

    @Column(name = "receipt_date")
    private LocalDateTime receiptDate = LocalDateTime.now();

    @Column(columnDefinition = "TEXT")
    private String notes;

    private String condition = "Good";

    public GoodsReceipt() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getPoId() { return poId; }
    public void setPoId(Long poId) { this.poId = poId; }

    public PurchaseOrder getPurchaseOrder() { return purchaseOrder; }
    public void setPurchaseOrder(PurchaseOrder purchaseOrder) { this.purchaseOrder = purchaseOrder; }

    public Long getReceivedById() { return receivedById; }
    public void setReceivedById(Long receivedById) { this.receivedById = receivedById; }

    public User getReceivedBy() { return receivedBy; }
    public void setReceivedBy(User receivedBy) { this.receivedBy = receivedBy; }

    public LocalDateTime getReceiptDate() { return receiptDate; }
    public void setReceiptDate(LocalDateTime receiptDate) { this.receiptDate = receiptDate; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

    public String getCondition() { return condition; }
    public void setCondition(String condition) { this.condition = condition; }
}
