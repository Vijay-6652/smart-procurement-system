package com.procuresphere.model;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "supplier_ratings")
public class SupplierRating {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "supplier_id", nullable = false)
    private Long supplierId;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "supplier_id", insertable = false, updatable = false)
    private Supplier supplier;

    @Column(name = "po_id")
    private Long poId;

    @Column(name = "rated_by_id")
    private Long ratedById;

    @Column(name = "delivery_score")
    private Double deliveryScore = 5.0;

    @Column(name = "quality_score")
    private Double qualityScore = 5.0;

    @Column(name = "price_score")
    private Double priceScore = 5.0;

    @Column(columnDefinition = "TEXT")
    private String comments;

    @Column(name = "created_at")
    private LocalDateTime createdAt = LocalDateTime.now();

    public SupplierRating() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public Long getSupplierId() { return supplierId; }
    public void setSupplierId(Long supplierId) { this.supplierId = supplierId; }

    public Supplier getSupplier() { return supplier; }
    public void setSupplier(Supplier supplier) { this.supplier = supplier; }

    public Long getPoId() { return poId; }
    public void setPoId(Long poId) { this.poId = poId; }

    public Long getRatedById() { return ratedById; }
    public void setRatedById(Long ratedById) { this.ratedById = ratedById; }

    public Double getDeliveryScore() { return deliveryScore != null ? deliveryScore : 5.0; }
    public void setDeliveryScore(Double deliveryScore) { this.deliveryScore = deliveryScore; }

    public Double getQualityScore() { return qualityScore != null ? qualityScore : 5.0; }
    public void setQualityScore(Double qualityScore) { this.qualityScore = qualityScore; }

    public Double getPriceScore() { return priceScore != null ? priceScore : 5.0; }
    public void setPriceScore(Double priceScore) { this.priceScore = priceScore; }

    public String getComments() { return comments; }
    public void setComments(String comments) { this.comments = comments; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
