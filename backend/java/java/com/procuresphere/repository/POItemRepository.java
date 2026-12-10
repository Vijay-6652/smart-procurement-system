package com.procuresphere.repository;

import com.procuresphere.model.POItem;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
public interface POItemRepository extends JpaRepository<POItem, Long> {
    List<POItem> findByPoId(Long poId);
}
