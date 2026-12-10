package com.procuresphere.controller;

import com.procuresphere.model.Category;
import com.procuresphere.model.Department;
import com.procuresphere.model.PurchaseOrder;
import com.procuresphere.model.Supplier;
import com.procuresphere.repository.CategoryRepository;
import com.procuresphere.repository.DepartmentRepository;
import com.procuresphere.repository.PurchaseOrderRepository;
import com.procuresphere.repository.SupplierRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ResponseBody;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Controller
public class ApiController {

    @Autowired private CategoryRepository categoryRepository;
    @Autowired private DepartmentRepository departmentRepository;
    @Autowired private SupplierRepository supplierRepository;
    @Autowired private PurchaseOrderRepository purchaseOrderRepository;

    @GetMapping("/api-docs")
    public String apiDocs() {
        return "api_docs";
    }

    @GetMapping("/api/v1/ping")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> ping() {
        Map<String, Object> res = new HashMap<>();
        res.put("status", "ok");
        res.put("service", "procuresphere-backend");
        res.put("timestamp", System.currentTimeMillis());
        return ResponseEntity.ok(res);
    }

    @GetMapping("/api/v1/categories")
    @ResponseBody
    public ResponseEntity<List<Category>> getCategories() {
        return ResponseEntity.ok(categoryRepository.findAll());
    }

    @GetMapping("/api/v1/departments")
    @ResponseBody
    public ResponseEntity<List<Department>> getDepartments() {
        return ResponseEntity.ok(departmentRepository.findAll());
    }

    @GetMapping("/api/v1/suppliers")
    @ResponseBody
    public ResponseEntity<List<Supplier>> getSuppliers() {
        return ResponseEntity.ok(supplierRepository.findByStatus("Active"));
    }

    @GetMapping("/api/v1/spend-summary")
    @ResponseBody
    public ResponseEntity<Map<String, Object>> getSpendSummary() {
        double total = 0.0;
        for (PurchaseOrder p : purchaseOrderRepository.findAll()) {
            if (p.getTotalAmount() != null) total += p.getTotalAmount();
        }
        Map<String, Object> res = new HashMap<>();
        res.put("totalSpend", total);
        res.put("totalPOs", purchaseOrderRepository.count());
        res.put("activeSuppliers", supplierRepository.countByStatus("Active"));
        return ResponseEntity.ok(res);
    }
}
