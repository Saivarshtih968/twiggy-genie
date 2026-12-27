\# Twiggy Genie 🍽️



\*\*Order food from any AI assistant, over MCP.\*\*



Twiggy Genie is an AI-powered food ordering platform that connects natural-language food requests to restaurant discovery, menu browsing, cart management, order previews, and order tracking through the Model Context Protocol (MCP).



\## Features



\- User authentication with JWT

\- Personalized dietary preferences and allergen profiles

\- Restaurant discovery and menu filtering

\- Shopping cart management

\- Order preview and confirmation workflow

\- Order tracking and cancellation

\- MCP server with eight food-ordering tools

\- PostgreSQL database with restaurant and dish datasets



\## Tech Stack



\- Python, FastAPI

\- PostgreSQL, SQLAlchemy

\- Model Context Protocol (MCP)

\- JWT Authentication

\- Pydantic



\## MCP Tools



1\. `search\_restaurants`

2\. `get\_menu`

3\. `add\_to\_cart`

4\. `view\_cart`

5\. `preview\_order`

6\. `place\_order`

7\. `track\_order`

8\. `cancel\_order`



\## Run Locally



```bash

cd backend

python -m venv venv

pip install -r requirements.txt

python -m app.create\_tables

python -m uvicorn app.main:app --reload

```



API documentation: http://127.0.0.1:8000/docs



MCP endpoint: http://127.0.0.1:8000/mcp



Configure your PostgreSQL connection and JWT secret in `backend/.env` before running.



\## Project Status



Backend authentication, commerce APIs, order confirmation, and MCP server implementation are committed. Genie frontend and deployment are pending.



\## Repository



https://github.com/Saivarshtih968/twiggy-genie

