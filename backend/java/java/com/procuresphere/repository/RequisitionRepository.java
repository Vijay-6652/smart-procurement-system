package com.procuresphere.repository;

import com.procuresphere.model.Requisition;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface RequisitionRepository extends JpaRepository<Requisition, Long> {
    Optional<Requisition> findByPrNumber(String prNumber);
    List<Requisition> findByRequesterIdOrderByCreatedAtDesc(Long requesterId);
    List<Requisition> findByDepartmentIdOrderByCreatedAtDesc(Long departmentId);
    List<Requisition> findByStatusOrderByCreatedAtDesc(String status);
    List<Requisition> findAllByOrderByCreatedAtDesc();
    long countByStatus(String status);
}
