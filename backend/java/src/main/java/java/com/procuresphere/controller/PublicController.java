package com.procuresphere.controller;

import com.procuresphere.config.GlobalModelAttributes.FlashMessage;
import com.procuresphere.model.ContactMessage;
import com.procuresphere.repository.ContactMessageRepository;
import com.procuresphere.repository.PurchaseOrderRepository;
import com.procuresphere.repository.SupplierRepository;
import jakarta.servlet.http.HttpSession;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Controller
public class PublicController {

    @Autowired
    private SupplierRepository supplierRepository;

    @Autowired
    private PurchaseOrderRepository purchaseOrderRepository;

    @Autowired
    private ContactMessageRepository contactMessageRepository;

    @GetMapping("/")
    public String home(Model model) {
        long supplierCount = supplierRepository.countByStatus("Active");
        long poCount = purchaseOrderRepository.count();
        model.addAttribute("supplier_count", supplierCount);
        model.addAttribute("po_count", poCount);
        return "public/home";
    }

    @GetMapping("/about")
    public String about() {
        return "public/about";
    }

    @GetMapping("/how-it-works")
    public String howItWorks() {
        return "public/how_it_works";
    }

    @GetMapping("/features")
    public String features() {
        return "public/features";
    }

    @GetMapping("/faq")
    public String faq() {
        return "public/faq";
    }

    @GetMapping("/contact")
    public String contact() {
        return "public/contact";
    }

    @PostMapping("/contact")
    public String handleContact(
        @RequestParam(required = false) String name,
        @RequestParam(required = false) String email,
        @RequestParam(required = false) String company,
        @RequestParam(required = false) String subject,
        @RequestParam(required = false) String message,
        HttpSession session
    ) {
        List<FlashMessage> flashList = new ArrayList<>();
        if (name == null || name.isBlank() || email == null || email.isBlank() || subject == null || subject.isBlank() || message == null || message.isBlank()) {
            flashList.add(new FlashMessage("danger", "Please fill in all required fields."));
            session.setAttribute("flash_messages", flashList);
            return "redirect:/contact";
        }

        ContactMessage msg = new ContactMessage();
        msg.setName(name.trim());
        msg.setEmail(email.trim());
        msg.setCompany(company != null ? company.trim() : null);
        msg.setSubject(subject.trim());
        msg.setMessage(message.trim());
        msg.setCreatedAt(LocalDateTime.now());
        msg.setIsRead(false);
        contactMessageRepository.save(msg);

        flashList.add(new FlashMessage("success", "Thank you for contacting us! We will get back to you shortly."));
        session.setAttribute("flash_messages", flashList);
        return "redirect:/contact";
    }
}
