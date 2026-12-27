\# Twiggy Genie — System Architecture



\## 1. Overview



Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, browse menus, manage carts, preview orders, and place orders through natural language and the Model Context Protocol (MCP).



\## 2. Technology Stack



\- Backend: Python, FastAPI

\- Database: PostgreSQL

\- ORM: SQLAlchemy

\- Validation: Pydantic

\- Authentication: JWT Bearer tokens

\- MCP: Official MCP Python SDK, FastMCP

\- Frontend: Planned React and Vite integration



\## 3. Backend Architecture



The backend follows a modular monolithic architecture.



\- `app/api/` — Authentication, profiles, restaurant discovery, cart and order endpoints.

\- `app/models/` — SQLAlchemy database models.

\- `app/schemas/` — Request and response validation.

\- `app/auth/` — JWT authentication and authorization.

\- `app/services/` — Business logic and order processing.

\- `app/mcp\_server.py` — MCP server and food-ordering tools.

\- `app/database.py` — Database connection and session management.



\## 4. MCP Server



The MCP server exposes a Streamable HTTP endpoint:



`/mcp`



It provides eight tools:



1\. `search\_restaurants` — Find restaurants using location and preferences.

2\. `get\_menu` — Retrieve restaurant menus while applying dietary restrictions.

3\. `add\_to\_cart` — Add eligible dishes to the user's cart.

4\. `view\_cart` — View the current cart.

5\. `preview\_order` — Validate the cart and generate an order confirmation ID.

6\. `place\_order` — Place an order using a valid confirmation ID.

7\. `track\_order` — Retrieve the status of an order.

8\. `cancel\_order` — Cancel an eligible order.



\## 5. Authentication and User Isolation



The API uses JWT Bearer authentication.



The MCP server validates the bearer token, checks the associated user and verifies that the account is active.



Each user's cart, profile and orders are scoped to their authenticated identity.



\## 6. Order Confirmation Flow



1\. The user adds dishes to their cart.

2\. The system validates dietary preferences and allergens.

3\. The user requests an order preview.

4\. The backend calculates the subtotal, delivery fee and estimated delivery time.

5\. A short-lived confirmation ID is generated and associated with the user and cart snapshot.

6\. The user explicitly confirms the order.

7\. The backend verifies the confirmation ID, ownership, expiry and cart integrity.

8\. The order is created and the confirmation is marked as used.

9\. The cart is cleared.



A confirmation cannot be reused or used by another user.



\## 7. Guardrails



\- Enforce dietary preferences.

\- Reject dishes containing declared allergens.

\- Prevent unauthorized access to another user's data.

\- Require order preview and confirmation before placing an order.

\- Reject expired or reused confirmation IDs.

\- Treat restaurant-provided descriptions as untrusted content.



\## 8. Database



PostgreSQL stores users, profiles, restaurants, dishes, carts, cart items, orders, order items and order confirmations.



The restaurant dataset contains 120 restaurants and 3,000 dishes across six cities.



\## 9. Current Implementation Status



Implemented:

\- Authentication and user profiles.

\- Restaurant and menu APIs.

\- Cart and order APIs.

\- Order preview and confirmation logic.

\- MCP tool implementation.



Remaining verification and development:

\- End-to-end MCP client authentication and tool execution.

\- Genie chat frontend integration.

\- Full-stack testing.

\- Public deployment.



\## 10. Local Development



Start the backend from the `backend` directory:



```bash

python -m uvicorn app.main:app --reload

```



API documentation:



`http://127.0.0.1:8000/docs`



MCP endpoint:



`http://127.0.0.1:8000/mcp`



