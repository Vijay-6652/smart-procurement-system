package com.procuresphere.config;

import com.procuresphere.model.User;
import com.procuresphere.repository.NotificationRepository;
import com.procuresphere.repository.UserRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;

import java.util.*;

@ControllerAdvice
public class GlobalModelAttributes {

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private NotificationRepository notificationRepository;

    public record FlashMessage(String category, String text) {}

    @ModelAttribute("app_name")
    public String getAppName() {
        return "ProcureSphere";
    }

    @ModelAttribute("current_user")
    public Object getCurrentUser(HttpSession session) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId != null) {
            Optional<User> userOpt = userRepository.findById(userId);
            if (userOpt.isPresent()) {
                User user = userOpt.get();
                long unread = notificationRepository.countByUserIdAndIsReadFalse(user.getId());
                user.setUnreadNotificationsCount((int) unread);
                return user;
            }
        }
        // Unauthenticated user representation
        Map<String, Object> anonymous = new HashMap<>();
        anonymous.put("is_authenticated", false);
        anonymous.put("isAuthenticated", false);
        anonymous.put("role", "");
        anonymous.put("full_name", "");
        anonymous.put("fullName", "");
        anonymous.put("email", "");
        anonymous.put("initial", "U");
        return anonymous;
    }

    @ModelAttribute("unread_notifications")
    public int getUnreadNotifications(HttpSession session) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId != null) {
            return (int) notificationRepository.countByUserIdAndIsReadFalse(userId);
        }
        return 0;
    }

    @ModelAttribute("request")
    public Map<String, Object> getRequestInfo(HttpServletRequest request) {
        Map<String, Object> reqInfo = new HashMap<>();
        String uri = request.getRequestURI();
        reqInfo.put("endpoint", uriToEndpoint(uri));
        reqInfo.put("path", uri);
        return reqInfo;
    }

    @ModelAttribute("messages")
    public List<FlashMessage> getFlashMessages(HttpSession session) {
        @SuppressWarnings("unchecked")
        List<FlashMessage> msgs = (List<FlashMessage>) session.getAttribute("flash_messages");
        if (msgs != null && !msgs.isEmpty()) {
            List<FlashMessage> copy = new ArrayList<>(msgs);
            session.removeAttribute("flash_messages");
            return copy;
        }
        return List.of();
    }

    private String uriToEndpoint(String uri) {
        if (uri == null || uri.equals("/")) return "public.home";
        if (uri.startsWith("/auth/login")) return "auth.login";
        if (uri.startsWith("/auth/register")) return "auth.register";
        if (uri.startsWith("/auth/profile")) return "auth.profile";
        if (uri.startsWith("/auth/notifications")) return "auth.notifications";

        if (uri.startsWith("/admin/dashboard")) return "admin.dashboard";
        if (uri.startsWith("/admin/users")) return "admin.users";
        if (uri.startsWith("/admin/suppliers")) return "admin.suppliers";
        if (uri.startsWith("/admin/departments")) return "admin.departments";
        if (uri.startsWith("/admin/categories")) return "admin.categories";
        if (uri.startsWith("/admin/approval-rules")) return "admin.approval_rules";
        if (uri.startsWith("/admin/workflow-monitor")) return "admin.workflow_monitor";
        if (uri.startsWith("/admin/audit-log")) return "admin.audit_log";
        if (uri.startsWith("/admin/messages")) return "admin.messages";

        if (uri.startsWith("/department/dashboard")) return "department.dashboard";
        if (uri.startsWith("/department/create-pr")) return "department.create_pr";
        if (uri.startsWith("/department/my-requisitions")) return "department.my_requisitions";

        if (uri.startsWith("/approver/dashboard")) return "approver.dashboard";
        if (uri.startsWith("/approver/inbox")) return "approver.inbox";
        if (uri.startsWith("/approver/history")) return "approver.history";

        if (uri.startsWith("/procurement/dashboard")) return "procurement.dashboard";
        if (uri.startsWith("/procurement/approved-prs")) return "procurement.approved_prs";
        if (uri.startsWith("/procurement/po-list")) return "procurement.po_list";
        if (uri.startsWith("/procurement/supplier-performance")) return "procurement.supplier_performance";

        if (uri.startsWith("/supplier/dashboard")) return "supplier_portal.dashboard";
        if (uri.startsWith("/supplier/my-pos")) return "supplier_portal.my_pos";
        if (uri.startsWith("/supplier/profile")) return "supplier_portal.supplier_profile";

        if (uri.startsWith("/reports/spend-analysis")) return "reports.spend_analysis";
        if (uri.startsWith("/reports/budget-utilization")) return "reports.budget_utilization";
        if (uri.startsWith("/reports/po-status")) return "reports.po_status";
        if (uri.startsWith("/reports/pending-approvals")) return "reports.pending_approvals";
        if (uri.startsWith("/reports/supplier-performance")) return "reports.supplier_performance";
        if (uri.startsWith("/reports")) return "reports.index";

        if (uri.startsWith("/about")) return "public.about";
        if (uri.startsWith("/how-it-works")) return "public.how_it_works";
        if (uri.startsWith("/features")) return "public.features";
        if (uri.startsWith("/faq")) return "public.faq";
        if (uri.startsWith("/contact")) return "public.contact";

        return uri.replace('/', '.');
    }
}
