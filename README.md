# Smart Procurement & Purchase Order Management System

A procurement management application (also referred to in the source as **ProcureSphere**) for managing purchasing workflows. The repository contains two implementations: a Flask/Python application at the repository root and a Spring Boot/Java application under `src/`.

## Technology stacks

- **Python application:** Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, SQLite, HTML/CSS.
- **Java application:** Spring Boot 3, Java 21, Spring Data JPA, SQLite, Pebble templates, Maven.

## Run the Flask application

1. Install Python 3.10 or later.
2. Create and activate a virtual environment.
3. Install dependencies and start the app:

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   python run.py
   ```

4. Open http://127.0.0.1:5000 in your browser.
5. To populate sample records, run `python seed.py` from the repository root.

The Flask application creates its database tables when it starts. The local SQLite database is intentionally excluded from this repository; it will be created locally.

### Demo accounts

The seed script defines sample accounts and passwords for local demonstration. **Use them only in a local test environment.** Change or remove all demo credentials before deploying the application or using real data.

## Java / Spring Boot source

The repository also contains a Maven-based Spring Boot implementation in `src/main/java`. It targets Java 21 and can be launched with:

```bash
./mvnw spring-boot:run
```

On Windows, use `mvnw.cmd spring-boot:run`. The Java configuration points to a local SQLite file named `procurement.db` and has Hibernate schema generation disabled. A compatible, initialized database/schema is therefore required before running this implementation. The database is not included in this public source package.

## Repository contents

- `app/` — Flask application, blueprints, templates, static assets, and utilities.
- `src/` — Spring Boot application source and templates.
- `config.py`, `run.py`, `seed.py` — Flask configuration, entry point, and sample-data seeder.
- `requirements.txt` — Python dependencies.
- `pom.xml`, `mvnw`, `mvnw.cmd` — Maven build configuration and wrapper scripts.

## Security notes

- Do not commit `.env` files, production secrets, API tokens, local databases, or uploaded user documents.
- Set a strong `SECRET_KEY` through an environment variable before deployment. The fallback key in the development configuration is not suitable for production.
- Review and change all sample credentials and configuration before making the application publicly accessible.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).
