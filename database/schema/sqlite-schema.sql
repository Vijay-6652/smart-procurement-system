CREATE TABLE api_tokens (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	token VARCHAR(64) NOT NULL, 
	name VARCHAR(100), 
	is_active BOOLEAN, 
	last_used DATETIME, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE approval_rules (
	id INTEGER NOT NULL, 
	department_id INTEGER, 
	min_amount FLOAT, 
	max_amount FLOAT, 
	level INTEGER NOT NULL, 
	approver_role VARCHAR(50) NOT NULL, 
	approver_user_id INTEGER, 
	description VARCHAR(200), 
	is_active BOOLEAN, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id), 
	FOREIGN KEY(approver_user_id) REFERENCES users (id)
);
CREATE TABLE approvals (
	id INTEGER NOT NULL, 
	requisition_id INTEGER NOT NULL, 
	approver_id INTEGER, 
	level INTEGER NOT NULL, 
	approver_role VARCHAR(50) NOT NULL, 
	status VARCHAR(20), 
	comments TEXT, 
	created_at DATETIME, 
	acted_at DATETIME, 
	due_date DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requisition_id) REFERENCES requisitions (id), 
	FOREIGN KEY(approver_id) REFERENCES users (id)
);
CREATE TABLE audit_logs (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	action VARCHAR(100) NOT NULL, 
	entity VARCHAR(50), 
	entity_id INTEGER, 
	ip_address VARCHAR(45), 
	before_value TEXT, 
	after_value TEXT, 
	description TEXT, 
	timestamp DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE categories (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	code VARCHAR(20) NOT NULL, 
	description TEXT, 
	parent_id INTEGER, 
	is_active BOOLEAN, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (code), 
	FOREIGN KEY(parent_id) REFERENCES categories (id)
);
CREATE TABLE contact_messages (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	company VARCHAR(100), 
	subject VARCHAR(200) NOT NULL, 
	message TEXT NOT NULL, 
	is_read BOOLEAN, 
	created_at DATETIME, 
	PRIMARY KEY (id)
);
CREATE TABLE departments (
	id INTEGER NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	code VARCHAR(10) NOT NULL, 
	budget FLOAT, 
	used_budget FLOAT, 
	head_user_id INTEGER, 
	description TEXT, 
	is_active BOOLEAN, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	UNIQUE (code), 
	FOREIGN KEY(head_user_id) REFERENCES users (id)
);
CREATE TABLE goods_receipts (
	id INTEGER NOT NULL, 
	po_id INTEGER NOT NULL, 
	received_by_id INTEGER, 
	receipt_date DATETIME, 
	notes TEXT, 
	condition VARCHAR(50), 
	PRIMARY KEY (id), 
	FOREIGN KEY(po_id) REFERENCES purchase_orders (id), 
	FOREIGN KEY(received_by_id) REFERENCES users (id)
);
CREATE TABLE invoices (
	id INTEGER NOT NULL, 
	po_id INTEGER NOT NULL, 
	supplier_id INTEGER NOT NULL, 
	invoice_number VARCHAR(50) NOT NULL, 
	amount FLOAT NOT NULL, 
	invoice_date DATE, 
	due_date DATE, 
	status VARCHAR(30), 
	notes TEXT, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(po_id) REFERENCES purchase_orders (id), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id)
);
CREATE TABLE notifications (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	message VARCHAR(500) NOT NULL, 
	icon VARCHAR(50), 
	link VARCHAR(255), 
	is_read BOOLEAN, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE po_items (
	id INTEGER NOT NULL, 
	po_id INTEGER NOT NULL, 
	item_name VARCHAR(200) NOT NULL, 
	description TEXT, 
	quantity FLOAT NOT NULL, 
	unit VARCHAR(30), 
	unit_price FLOAT NOT NULL, 
	delivered_quantity FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(po_id) REFERENCES purchase_orders (id)
);
CREATE TABLE purchase_orders (
	id INTEGER NOT NULL, 
	po_number VARCHAR(20) NOT NULL, 
	requisition_id INTEGER, 
	supplier_id INTEGER NOT NULL, 
	officer_id INTEGER NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	delivery_date DATE, 
	delivery_address TEXT, 
	terms TEXT, 
	total_amount FLOAT, 
	tax_amount FLOAT, 
	discount_amount FLOAT, 
	notes TEXT, 
	created_at DATETIME, 
	updated_at DATETIME, 
	acknowledged_at DATETIME, 
	delivered_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requisition_id) REFERENCES requisitions (id), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id), 
	FOREIGN KEY(officer_id) REFERENCES users (id)
);
CREATE TABLE requisition_items (
	id INTEGER NOT NULL, 
	requisition_id INTEGER NOT NULL, 
	item_name VARCHAR(200) NOT NULL, 
	description TEXT, 
	category_id INTEGER, 
	quantity FLOAT NOT NULL, 
	unit VARCHAR(30), 
	unit_price FLOAT NOT NULL, 
	justification TEXT, 
	preferred_supplier_id INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requisition_id) REFERENCES requisitions (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id), 
	FOREIGN KEY(preferred_supplier_id) REFERENCES suppliers (id)
);
CREATE TABLE requisitions (
	id INTEGER NOT NULL, 
	pr_number VARCHAR(20) NOT NULL, 
	department_id INTEGER NOT NULL, 
	requester_id INTEGER NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	total_amount FLOAT, 
	urgency VARCHAR(20), 
	notes TEXT, 
	required_by DATE, 
	current_approval_level INTEGER, 
	rejection_reason TEXT, 
	created_at DATETIME, 
	updated_at DATETIME, 
	submitted_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id), 
	FOREIGN KEY(requester_id) REFERENCES users (id)
);
CREATE TABLE supplier_ratings (
	id INTEGER NOT NULL, 
	supplier_id INTEGER NOT NULL, 
	po_id INTEGER, 
	rated_by_id INTEGER, 
	delivery_score FLOAT, 
	quality_score FLOAT, 
	price_score FLOAT, 
	comments TEXT, 
	created_at DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(supplier_id) REFERENCES suppliers (id), 
	FOREIGN KEY(po_id) REFERENCES purchase_orders (id), 
	FOREIGN KEY(rated_by_id) REFERENCES users (id)
);
CREATE TABLE suppliers (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	company_name VARCHAR(150) NOT NULL, 
	gst_id VARCHAR(50), 
	contact_person VARCHAR(100) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	phone VARCHAR(20), 
	address TEXT, 
	category_id INTEGER, 
	bank_name VARCHAR(100), 
	bank_account VARCHAR(50), 
	bank_ifsc VARCHAR(20), 
	status VARCHAR(30) NOT NULL, 
	overall_score FLOAT, 
	notes TEXT, 
	created_at DATETIME, 
	validated_at DATETIME, 
	validated_by_id INTEGER, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(category_id) REFERENCES categories (id), 
	FOREIGN KEY(validated_by_id) REFERENCES users (id)
);
CREATE TABLE users (
	id INTEGER NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	password_hash VARCHAR(256) NOT NULL, 
	full_name VARCHAR(100) NOT NULL, 
	role VARCHAR(30) NOT NULL, 
	department_id INTEGER, 
	is_active BOOLEAN NOT NULL, 
	api_token VARCHAR(64), 
	login_attempts INTEGER, 
	locked_until DATETIME, 
	phone VARCHAR(20), 
	avatar_url VARCHAR(255), 
	created_at DATETIME, 
	last_login DATETIME, 
	PRIMARY KEY (id), 
	FOREIGN KEY(department_id) REFERENCES departments (id)
);
