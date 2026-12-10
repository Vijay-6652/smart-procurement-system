package com.procuresphere.repository;

import com.procuresphere.model.PurchaseOrder;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface PurchaseOrderRepository extends JpaRepository<PurchaseOrder, Long> {
    Optional<PurchaseOrder> findByPoNumber(String poNumber);
    List<PurchaseOrder> findBySupplierIdOrderByCreatedAtDesc(Long supplierId);
    List<PurchaseOrder> findByOfficerIdOrderByCreatedAtDesc(Long officerId);
    List<PurchaseOrder> findByStatusOrderByCreatedAtDesc(String status);
    List<PurchaseOrder> findAllByOrderByCreatedAtDesc();
    long countByStatus(String status);
}
