package com.procuresphere.repository;

import com.procuresphere.model.APIToken;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Optional;

@Repository
public interface APITokenRepository extends JpaRepository<APIToken, Long> {
    Optional<APIToken> findByToken(String token);
    List<APIToken> findByUserId(Long userId);
}
