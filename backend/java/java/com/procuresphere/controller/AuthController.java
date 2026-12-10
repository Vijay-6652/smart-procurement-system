package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.Department;
import com.procuresphere.model.Notification;
import com.procuresphere.model.Supplier;
import com.procuresphere.model.User;
import com.procuresphere.repository.DepartmentRepository;
import com.procuresphere.repository.NotificationRepository;
import com.procuresphere.repository.SupplierRepository;
import com.procuresphere.repository.UserRepository;
import com.procuresphere.service.AuditService;
import com.procuresphere.util.PasswordUtil;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

@Controller
@RequestMapping("/auth")
public class AuthController {

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private DepartmentRepository departmentRepository;

    @Autowired
    private SupplierRepository supplierRepository;

    @Autowired
    private NotificationRepository notificationRepository;

    @Autowired
    private AuditService auditService;

    @GetMapping("/login")
    public String loginPage(HttpSession session) {
        if (session.getAttribute("userId") != null) {
            return redirectAfterLogin((String) session.getAttribute("userRole"));
        }
        return "auth/login";
    }

    @PostMapping("/login")
    public String handleLogin(
        @RequestParam String email,
        @RequestParam String password,
        @RequestParam(required = false) String next,
        HttpSession session,
        HttpServletRequest request
    ) {
        List<FlashMessage> flashes = new ArrayList<>();
        String normalizedEmail = email != null ? email.trim().toLowerCase() : "";

        Optional<User> userOpt = userRepository.findByEmail(normalizedEmail);
        if (userOpt.isEmpty()) {
            flashes.add(new FlashMessage("danger", "Invalid email or password."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/login";
        }

        User user = userOpt.get();

        if (user.getLockedUntil() != null && user.getLockedUntil().isAfter(LocalDateTime.now())) {
            flashes.add(new FlashMessage("danger", "Account is locked. Try again later."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/login";
        }

        if (!PasswordUtil.checkPassword(password, user.getPasswordHash())) {
            int attempts = (user.getLoginAttempts() != null ? user.getLoginAttempts() : 0) + 1;
            user.setLoginAttempts(attempts);
            if (attempts >= 5) {
                user.setLockedUntil(LocalDateTime.now().plusMinutes(15));
                flashes.add(new FlashMessage("danger", "Too many failed attempts. Account locked for 15 minutes."));
            } else {
                flashes.add(new FlashMessage("danger", "Invalid email or password."));
            }
            userRepository.save(user);
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/login";
        }

        if (!Boolean.TRUE.equals(user.getIsActive())) {
            flashes.add(new FlashMessage("danger", "This account has been deactivated."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/login";
        }

        // Login success
        user.setLoginAttempts(0);
        user.setLockedUntil(null);
        user.setLastLogin(LocalDateTime.now());
        userRepository.save(user);

        session.setAttribute("userId", user.getId());
        session.setAttribute("userEmail", user.getEmail());
        session.setAttribute("userName", user.getFullName());
        session.setAttribute("userRole", user.getRole());

        auditService.log(user.getId(), "LOGIN", "User", user.getId(), null, null, "User logged in successfully", request);

        if (next != null && !next.isBlank() && !next.equals("/")) {
            return "redirect:" + next;
        }

        return redirectAfterLogin(user.getRole());
    }

    @GetMapping("/register")
    public String registerPage(Model model) {
        model.addAttribute("departments", departmentRepository.findAll());
        return "auth/register";
    }

    @PostMapping("/register")
    public String handleRegister(
        @RequestParam String full_name,
        @RequestParam String email,
        @RequestParam String password,
        @RequestParam(name = "confirm_password", required = false) String confirmPassword,
        @RequestParam(required = false) String role,
        @RequestParam(required = false) Long department_id,
        @RequestParam(required = false) String phone,
        @RequestParam(name = "company_name", required = false) String companyName,
        @RequestParam(name = "gst_id", required = false) String gstId,
        HttpSession session,
        HttpServletRequest request
    ) {
        List<FlashMessage> flashes = new ArrayList<>();
        String normalizedEmail = email != null ? email.trim().toLowerCase() : "";

        if (userRepository.findByEmail(normalizedEmail).isPresent()) {
            flashes.add(new FlashMessage("danger", "An account with that email already exists."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/register";
        }

        if (confirmPassword != null && !confirmPassword.isBlank() && !password.equals(confirmPassword)) {
            flashes.add(new FlashMessage("danger", "Passwords do not match."));
            session.setAttribute("flash_messages", flashes);
            return "redirect:/auth/register";
        }

        User user = new User();
        user.setFullName(full_name.trim());
        user.setEmail(normalizedEmail);
        user.setPasswordHash(PasswordUtil.hashPassword(password));
        user.setRole(role != null && !role.isBlank() ? role : "Department User");
        user.setDepartmentId(department_id);
        user.setPhone(phone);
        user.setIsActive(true);
        user.setCreatedAt(LocalDateTime.now());
        user = userRepository.save(user);

        if ("Supplier".equalsIgnoreCase(user.getRole()) && companyName != null && !companyName.isBlank()) {
            Supplier s = new Supplier();
            s.setUserId(user.getId());
            s.setCompanyName(companyName.trim());
            s.setGstId(gstId);
            s.setContactPerson(full_name.trim());
            s.setEmail(normalizedEmail);
            s.setPhone(phone);
            s.setStatus("Pending Validation");
            s.setCreatedAt(LocalDateTime.now());
            supplierRepository.save(s);
        }

        auditService.log(user.getId(), "REGISTER", "User", user.getId(), null, null, "User registered account", request);

        flashes.add(new FlashMessage("success", "Account created successfully! Please sign in."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/auth/login";
    }

    @GetMapping("/logout")
    public String logout(HttpSession session, HttpServletRequest request) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId != null) {
            auditService.log(userId, "LOGOUT", "User", userId, null, null, "User logged out", request);
        }
        session.invalidate();
        return "redirect:/auth/login";
    }

    @GetMapping("/forgot-password")
    public String forgotPasswordPage() {
        return "auth/forgot_password";
    }

    @PostMapping("/forgot-password")
    public String handleForgotPassword(@RequestParam String email, HttpSession session) {
        List<FlashMessage> flashes = new ArrayList<>();
        flashes.add(new FlashMessage("info", "If an account exists with that email, a password reset link has been dispatched."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/auth/login";
    }

    @GetMapping("/profile")
    public String profilePage(HttpSession session, Model model) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId == null) return "redirect:/auth/login";

        User user = userRepository.findById(userId).orElse(null);
        if (user == null) return "redirect:/auth/login";

        model.addAttribute("user", user);
        return "auth/profile";
    }

    @PostMapping("/profile")
    public String updateProfile(
        @RequestParam(required = false) String full_name,
        @RequestParam(required = false) String phone,
        @RequestParam(required = false) String old_password,
        @RequestParam(required = false) String new_password,
        HttpSession session,
        HttpServletRequest request
    ) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId == null) return "redirect:/auth/login";

        User user = userRepository.findById(userId).orElse(null);
        if (user == null) return "redirect:/auth/login";

        List<FlashMessage> flashes = new ArrayList<>();

        if (full_name != null && !full_name.isBlank()) {
            user.setFullName(full_name.trim());
        }
        if (phone != null) {
            user.setPhone(phone.trim());
        }

        if (old_password != null && !old_password.isBlank() && new_password != null && !new_password.isBlank()) {
            if (PasswordUtil.checkPassword(old_password, user.getPasswordHash())) {
                user.setPasswordHash(PasswordUtil.hashPassword(new_password));
                flashes.add(new FlashMessage("success", "Password updated successfully."));
            } else {
                flashes.add(new FlashMessage("danger", "Current password incorrect."));
                session.setAttribute("flash_messages", flashes);
                return "redirect:/auth/profile";
            }
        }

        userRepository.save(user);
        session.setAttribute("userName", user.getFullName());
        flashes.add(new FlashMessage("success", "Profile updated successfully."));
        session.setAttribute("flash_messages", flashes);
        return "redirect:/auth/profile";
    }

    @GetMapping("/notifications")
    public String notificationsPage(HttpSession session, Model model) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId == null) return "redirect:/auth/login";

        List<Notification> notifs = notificationRepository.findByUserIdOrderByCreatedAtDesc(userId);
        model.addAttribute("notifications", notifs);
        return "auth/notifications";
    }

    @PostMapping("/notifications/{id}/read")
    @ResponseBody
    public String markNotificationRead(@PathVariable Long id, HttpSession session) {
        Long userId = (Long) session.getAttribute("userId");
        if (userId != null) {
            notificationRepository.findById(id).ifPresent(n -> {
                if (n.getUserId().equals(userId)) {
                    n.setIsRead(true);
                    notificationRepository.save(n);
                }
            });
        }
        return "OK";
    }

    private String redirectAfterLogin(String role) {
        if ("Admin".equalsIgnoreCase(role)) return "redirect:/admin/dashboard";
        if ("Department User".equalsIgnoreCase(role)) return "redirect:/department/dashboard";
        if ("Approver".equalsIgnoreCase(role)) return "redirect:/approver/dashboard";
        if ("Procurement Officer".equalsIgnoreCase(role)) return "redirect:/procurement/dashboard";
        if ("Supplier".equalsIgnoreCase(role)) return "redirect:/supplier/dashboard";
        return "redirect:/";
    }
}
