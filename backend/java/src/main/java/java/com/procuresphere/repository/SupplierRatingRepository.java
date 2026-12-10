package com.procuresphere.repository;

import com.procuresphere.model.SupplierRating;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface SupplierRatingRepository extends JpaRepository<SupplierRating, Long> {
    List<SupplierRating> findBySupplierId(Long supplierId);
    List<SupplierRating> findByPoId(Long poId);
}
