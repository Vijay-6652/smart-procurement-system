package com.procuresphere.repository;

import com.procuresphere.model.Approval;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface ApprovalRepository extends JpaRepository<Approval, Long> {
    List<Approval> findByRequisitionIdOrderByLevelAsc(Long requisitionId);
    List<Approval> findByApproverIdAndStatus(Long approverId, String status);
    List<Approval> findByApproverRoleAndStatus(String approverRole, String status);
    List<Approval> findByStatus(String status);
    long countByStatus(String status);
}
