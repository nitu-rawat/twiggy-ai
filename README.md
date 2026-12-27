# 🌿 Twiggy Genie
### AI-Powered Food Ordering Assistant | FastAPI · Python · Model Context Protocol (MCP)

**Order food through natural conversations with an AI assistant.**

Twiggy Genie is an AI-powered food ordering system that connects conversational AI with real backend operations through the Model Context Protocol (MCP). It helps users discover restaurants, explore menus, manage carts, preview orders, and track their food orders.

---

## ✨ Key Features

- **Restaurant Discovery:** Search restaurants based on available data.
- **Menu Exploration:** Browse dishes, prices, and restaurant menus.
- **Smart Food Preferences:** Support for dietary preferences and allergen checks.
- **Cart Management:** Add dishes, view cart items, and manage quantities.
- **Order Preview:** Review order details and total cost before placing an order.
- **Confirmation Workflow:** Require explicit confirmation before finalizing an order.
- **Order Tracking:** Check the status of placed orders.
- **Order Cancellation:** Cancel eligible orders.
- **Authenticated Operations:** Protect MCP requests using bearer-token authentication.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core development |
| FastAPI | Backend API |
| Model Context Protocol (MCP) | AI-to-backend tool communication |
| SQLAlchemy | Database operations |
| SQLite | Data persistence |
| Pandas | Dataset processing |
| Groq API | AI integration |
| REST API | Backend communication |

## 🧠 How It Works

1. The user interacts with the AI assistant using natural language.
2. The assistant identifies the required food-ordering operation.
3. MCP exposes backend functionality as callable tools.
4. The FastAPI backend processes authenticated requests.
5. The system checks food preferences, allergens, cart details, and order confirmation.
6. The user can review and track order information.

## 🔌 MCP Tools

Twiggy Genie exposes the following tools:

| Tool | Function |
|---|---|
| `search_restaurants_tool` | Find restaurants |
| `get_menu_tool` | Retrieve restaurant menus |
| `add_to_cart_tool` | Add dishes to cart |
| `view_cart_tool` | View cart details |
| `preview_order_tool` | Preview an order |
| `confirm_order_preview_tool` | Confirm an order preview |
| `place_order_tool` | Place an order |
| `track_order_tool` | Track an order |
| `cancel_order_tool` | Cancel an order |

## 🏗️ Architecture

```text
        User
          |
          v
   AI Assistant
          |
          v
    MCP Client
          |
          v
     MCP Server
          |
          v
    FastAPI Backend
          |
          v
  Business Logic Layer
          |
          v
   SQLite Database
```

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd TwiggyGenie
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

**Windows:**
```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
TWIGGY_TOKEN=your_evaluation_token
```

Never upload your actual `.env` file or API keys to GitHub.

### 6. Start the FastAPI backend

```bash
uvicorn app.main:app --reload --port 8000
```

### 7. Explore the API

Open:

`http://127.0.0.1:8000/docs`

## 📸 Screenshots & Demo

Add actual screenshots of:

- FastAPI Swagger documentation
- Successful MCP connection
- Available MCP tools
- Restaurant search and menu results
- Cart and order preview

## 🔐 Security

- Environment variables are used for sensitive configuration.
- MCP requests use bearer-token authentication.
- Order confirmation is separated from order preview.
- API keys and private credentials should never be committed to the repository.

## 🔮 Future Improvements

- Integration with more restaurant and food delivery services.
- Real-time restaurant availability and order updates.
- Deployment with cloud infrastructure.
- Improved conversational personalization.
- Automated testing and monitoring.

## 👩‍💻 Project Information

**Project:** Twiggy Genie  
**Category:** AI Engineering | Backend Development | MCP  
**Developer:** Nitu Rawat

---

*Built to explore how conversational AI can interact with real-world applications through the Model Context Protocol.*
