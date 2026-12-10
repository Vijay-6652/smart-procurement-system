package com.procuresphere.service;

import com.procuresphere.model.AuditLog;
import com.procuresphere.repository.AuditLogRepository;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;

@Service
public class AuditService {

    @Autowired
    private AuditLogRepository auditLogRepository;

    public void log(Long userId, String action, String entity, Long entityId, String beforeValue, String afterValue, String description, HttpServletRequest request) {
        AuditLog log = new AuditLog();
        log.setUserId(userId);
        log.setAction(action);
        log.setEntity(entity);
        log.setEntityId(entityId);
        log.setBeforeValue(beforeValue);
        log.setAfterValue(afterValue);
        log.setDescription(description);
        log.setTimestamp(LocalDateTime.now());

        if (request != null) {
            String ip = request.getHeader("X-Forwarded-For");
            if (ip == null || ip.isEmpty() || "unknown".equalsIgnoreCase(ip)) {
                ip = request.getRemoteAddr();
            }
            log.setIpAddress(ip);
        }

        auditLogRepository.save(log);
    }
}
