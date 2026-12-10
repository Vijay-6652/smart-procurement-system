package com.procuresphere.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.pebbletemplates.pebble.extension.AbstractExtension;
import io.pebbletemplates.pebble.extension.Extension;
import io.pebbletemplates.pebble.extension.Filter;
import io.pebbletemplates.pebble.extension.Function;
import io.pebbletemplates.pebble.template.EvaluationContext;
import io.pebbletemplates.pebble.template.PebbleTemplate;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.*;

@Configuration
public class PebbleConfig {

    @Bean
    public Extension procurespherePebbleExtension() {
        return new AbstractExtension() {
            @Override
            public Map<String, Function> getFunctions() {
                Map<String, Function> funcs = new HashMap<>();

                // url_for function
                funcs.put("url_for", new Function() {
                    @Override
                    public List<String> getArgumentNames() {
                        return Arrays.asList("endpoint", "filename", "id", "supplier_id", "rule_id", "cat_id", "dept_id", "user_id", "pr_id", "po_id", "approval_id", "status", "page", "action");
                    }

                    @Override
                    public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        String endpoint = (String) args.get("0");
                        if (endpoint == null) endpoint = (String) args.get("endpoint");
                        if (endpoint == null) return "#";

                        if ("static".equals(endpoint)) {
                            Object filename = args.get("filename");
                            if (filename == null) filename = args.get("1");
                            return "/static/" + (filename != null ? filename.toString() : "");
                        }

                        Object id = args.get("id");
                        if (id == null) id = args.get("supplier_id");
                        if (id == null) id = args.get("rule_id");
                        if (id == null) id = args.get("cat_id");
                        if (id == null) id = args.get("dept_id");
                        if (id == null) id = args.get("user_id");
                        if (id == null) id = args.get("pr_id");
                        if (id == null) id = args.get("po_id");
                        if (id == null) id = args.get("approval_id");

                        String baseUrl = mapEndpointToUrl(endpoint, id);

                        // Collect any query params
                        StringBuilder query = new StringBuilder();
                        for (Map.Entry<String, Object> entry : args.entrySet()) {
                            String k = entry.getKey();
                            if ("0".equals(k) || "endpoint".equals(k) || "id".equals(k) || "supplier_id".equals(k) ||
                                "rule_id".equals(k) || "cat_id".equals(k) || "dept_id".equals(k) ||
                                "user_id".equals(k) || "pr_id".equals(k) || "po_id".equals(k) ||
                                "approval_id".equals(k) || "filename".equals(k) || "1".equals(k)) {
                                continue;
                            }
                            Object val = entry.getValue();
                            if (val != null) {
                                if (query.length() > 0) query.append("&");
                                else query.append("?");
                                query.append(URLEncoder.encode(k, StandardCharsets.UTF_8))
                                     .append("=")
                                     .append(URLEncoder.encode(val.toString(), StandardCharsets.UTF_8));
                            }
                        }

                        return baseUrl + query.toString();
                    }
                });

                // csrf_token function
                funcs.put("csrf_token", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        return "procuresphere-csrf-token";
                    }
                });

                // get_flashed_messages function
                funcs.put("get_flashed_messages", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        Object msgs = context.getVariable("messages");
                        if (msgs instanceof List) {
                            return msgs;
                        }
                        return List.of();
                    }
                });

                // strftime function
                funcs.put("strftime", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        Object dateObj = args.get("0");
                        String formatStr = (String) args.get("1");
                        if (dateObj == null) return "—";
                        if (formatStr == null) formatStr = "%Y-%m-%d";

                        String javaFmt = formatStr
                            .replace("%Y", "yyyy")
                            .replace("%y", "yy")
                            .replace("%m", "MM")
                            .replace("%B", "MMMM")
                            .replace("%b", "MMM")
                            .replace("%d", "dd")
                            .replace("%H", "HH")
                            .replace("%M", "mm")
                            .replace("%S", "ss");

                        try {
                            DateTimeFormatter dtf = DateTimeFormatter.ofPattern(javaFmt, Locale.ENGLISH);
                            if (dateObj instanceof LocalDateTime ldt) {
                                return ldt.format(dtf);
                            } else if (dateObj instanceof LocalDate ld) {
                                return ld.format(dtf);
                            } else {
                                return dateObj.toString();
                            }
                        } catch (Exception e) {
                            return dateObj.toString();
                        }
                    }
                });

                // first_letter function
                funcs.put("first_letter", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        Object obj = args.get("0");
                        if (obj == null) return "U";
                        String s = obj.toString().trim();
                        if (s.isEmpty()) return "U";
                        return s.substring(0, 1).toUpperCase();
                    }
                });

                // last_chars function
                funcs.put("last_chars", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        Object obj = args.get("0");
                        if (obj == null) return "";
                        String s = obj.toString();
                        int n = 4;
                        if (args.containsKey("1") && args.get("1") instanceof Number num) {
                            n = num.intValue();
                        }
                        if (s.length() <= n) return s;
                        return s.substring(s.length() - n);
                    }
                });

                // format_currency function
                funcs.put("format_currency", new Function() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override public Object execute(Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        Object obj = args.get("0");
                        if (obj == null) return "0.00";
                        try {
                            double val = Double.parseDouble(obj.toString());
                            return String.format(Locale.US, "%,.2f", val);
                        } catch (Exception e) {
                            return obj.toString();
                        }
                    }
                });

                return funcs;
            }

            @Override
            public Map<String, Filter> getFilters() {
                Map<String, Filter> filters = new HashMap<>();

                final ObjectMapper objectMapper = new ObjectMapper();
                filters.put("tojson", new Filter() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override
                    public Object apply(Object input, Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        try {
                            return objectMapper.writeValueAsString(input);
                        } catch (Exception e) {
                            return "null";
                        }
                    }
                });

                filters.put("float", new Filter() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override
                    public Object apply(Object input, Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        if (input == null) return 0.0;
                        if (input instanceof Number) return ((Number) input).doubleValue();
                        try {
                            return Double.parseDouble(input.toString());
                        } catch (Exception e) {
                            return 0.0;
                        }
                    }
                });

                filters.put("int", new Filter() {
                    @Override public List<String> getArgumentNames() { return null; }
                    @Override
                    public Object apply(Object input, Map<String, Object> args, PebbleTemplate self, EvaluationContext context, int lineNumber) {
                        if (input == null) return 0;
                        if (input instanceof Number) return ((Number) input).intValue();
                        try {
                            return Integer.parseInt(input.toString());
                        } catch (Exception e) {
                            return 0;
                        }
                    }
                });

                return filters;
            }
        };
    }

    private static String mapEndpointToUrl(String endpoint, Object id) {
        String idStr = (id != null) ? id.toString() : "";
        return switch (endpoint) {
            case "public.home" -> "/";
            case "public.about" -> "/about";
            case "public.how_it_works" -> "/how-it-works";
            case "public.features" -> "/features";
            case "public.faq" -> "/faq";
            case "public.contact" -> "/contact";

            case "auth.login" -> "/auth/login";
            case "auth.register" -> "/auth/register";
            case "auth.logout" -> "/auth/logout";
            case "auth.forgot_password" -> "/auth/forgot-password";
            case "auth.profile" -> "/auth/profile";
            case "auth.notifications" -> "/auth/notifications";

            case "admin.dashboard" -> "/admin/dashboard";
            case "admin.users" -> "/admin/users";
            case "admin.suppliers" -> "/admin/suppliers";
            case "admin.supplier_detail" -> "/admin/suppliers/" + idStr;
            case "admin.departments" -> "/admin/departments";
            case "admin.categories" -> "/admin/categories";
            case "admin.approval_rules" -> "/admin/approval-rules";
            case "admin.workflow_monitor" -> "/admin/workflow-monitor";
            case "admin.audit_log" -> "/admin/audit-log";
            case "admin.messages" -> "/admin/messages";

            case "department.dashboard" -> "/department/dashboard";
            case "department.create_pr" -> "/department/create-pr";
            case "department.my_requisitions" -> "/department/my-requisitions";
            case "department.pr_detail" -> "/department/pr/" + idStr;
            case "department.edit_pr" -> "/department/pr/" + idStr + "/edit";

            case "approver.dashboard" -> "/approver/dashboard";
            case "approver.inbox" -> "/approver/inbox";
            case "approver.history" -> "/approver/history";
            case "approver.review_approval" -> "/approver/review/" + idStr;

            case "procurement.dashboard" -> "/procurement/dashboard";
            case "procurement.approved_prs" -> "/procurement/approved-prs";
            case "procurement.create_po" -> "/procurement/create-po/" + idStr;
            case "procurement.po_list" -> "/procurement/po-list";
            case "procurement.po_detail" -> "/procurement/po/" + idStr;
            case "procurement.supplier_performance" -> "/procurement/supplier-performance";

            case "supplier_portal.dashboard" -> "/supplier/dashboard";
            case "supplier_portal.my_pos" -> "/supplier/my-pos";
            case "supplier_portal.po_detail" -> "/supplier/po/" + idStr;
            case "supplier_portal.supplier_profile" -> "/supplier/profile";

            case "reports.index" -> "/reports/index";
            case "reports.spend_analysis" -> "/reports/spend-analysis";
            case "reports.budget_utilization" -> "/reports/budget-utilization";
            case "reports.po_status" -> "/reports/po-status";
            case "reports.pending_approvals" -> "/reports/pending-approvals";
            case "reports.supplier_performance" -> "/reports/supplier-performance";

            case "api.docs" -> "/api-docs";

            default -> "/" + endpoint.replace('.', '/');
        };
    }
}
