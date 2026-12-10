package com.procuresphere.repository;

import com.procuresphere.model.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface UserRepository extends JpaRepository<User, Long> {
    Optional<User> findByEmail(String email);
    Optional<User> findByApiToken(String apiToken);
    List<User> findByRole(String role);
    List<User> findByDepartmentId(Long departmentId);
    long countByRole(String role);
}
