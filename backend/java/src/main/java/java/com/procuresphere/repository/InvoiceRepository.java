package com.procuresphere.repository;

import com.procuresphere.model.Invoice;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface InvoiceRepository extends JpaRepository<Invoice, Long> {
    List<Invoice> findByPoId(Long poId);
    List<Invoice> findBySupplierId(Long supplierId);
}
