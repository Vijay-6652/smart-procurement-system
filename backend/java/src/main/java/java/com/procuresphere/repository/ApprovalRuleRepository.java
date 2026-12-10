package com.procuresphere.repository;

import com.procuresphere.model.ApprovalRule;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface ApprovalRuleRepository extends JpaRepository<ApprovalRule, Long> {
    List<ApprovalRule> findByDepartmentIdAndIsActiveTrue(Long departmentId);
    List<ApprovalRule> findByDepartmentIdIsNullAndIsActiveTrue();
    List<ApprovalRule> findByIsActiveTrueOrderByLevelAsc();
}
