
import json
from groq import AsyncGroq
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MODEL = "openai/gpt-oss-20b"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_restaurants_tool",
            "description": "Search restaurants by city, cuisine and minimum rating.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string"},
                    "cuisine": {"type": "string"},
                    "min_rating": {"type": "number"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_menu_tool",
            "description": "Get the menu of a restaurant.",
            "parameters": {
                "type": "object",
                "properties": {
                    "restaurant_id": {"type": "string"}
                },
                "required": ["restaurant_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_to_cart_tool",
            "description": "Add a dish to the user's cart.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dish_id": {"type": "string"},
                    "quantity": {"type": "integer"}
                },
                "required": ["dish_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "view_cart_tool",
            "description": "View the user's shopping cart.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "preview_order_tool",
            "description": "Preview the cart and get an order confirmation ID. For totals above 2000, ask for additional confirmation.",
            "parameters": {
                "type": "object",
                "properties": {
                    "additional_confirmation": {"type": "boolean"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "place_order_tool",
            "description": "Place an order using a valid confirmation ID, only after explicit user approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "confirmation_id": {"type": "string"}
                },
                "required": ["confirmation_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "track_order_tool",
            "description": "Track an order using its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"}
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_order_tool",
            "description": "Cancel an eligible order using its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer"}
                },
                "required": ["order_id"]
            }
        }
    }
]


SYSTEM_PROMPT = """
You are Twiggy Genie, a helpful AI food ordering assistant.

Rules:
1. Use MCP tools for restaurant, menu, cart and order information.
2. Ask questions when restaurant, dish or quantity is unclear.
3. Respect the user's diet and allergy restrictions enforced by the backend.
4. Always preview the cart before placing an order.
5. Show the total and confirmation ID from the preview.
6. Never place an order without explicit user approval.
7. Never invent restaurants, dishes, prices or order statuses.
8. Be friendly and concise. You can understand English and Hinglish.
"""


async def chat_with_twiggy(message: str, token: str, history=None):

    client = AsyncGroq()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    if history:
        messages.extend(history[-12:])

    messages.append({
        "role": "user",
        "content": message
    })

    explicit_yes = message.strip().lower() in {
        "yes",
        "yes place order",
        "confirm",
        "confirm order",
        "haan",
        "haan place order",
        "ji haan",
        "order place karo"
    }

    async with streamablehttp_client(
        "http://127.0.0.1:8001/mcp",
        headers={"Authorization": f"Bearer {token}"}
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            for _ in range(5):

                response = await client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    tools=TOOLS,
                    tool_choice="auto",
                    temperature=0.2
                )

                assistant_message = response.choices[0].message

                if not assistant_message.tool_calls:
                    return assistant_message.content or "How can I help you?"

                messages.append(
                    assistant_message.model_dump(exclude_none=True)
                )

                for tool_call in assistant_message.tool_calls:

                    tool_name = tool_call.function.name
                    arguments = json.loads(
                        tool_call.function.arguments or "{}"
                    )

                    if tool_name == "place_order_tool" and not explicit_yes:
                        result_text = (
                            "Please ask the user to explicitly confirm "
                            "the order before placing it."
                        )
                    else:
                        result = await session.call_tool(
                            tool_name,
                            arguments=arguments
                        )

                        result_text = "\n".join(
                            item.text
                            for item in (result.content or [])
                            if hasattr(item, "text")
                        )

                        if not result_text:
                            result_text = json.dumps(
                                getattr(result, "structuredContent", {}),
                                default=str
                            )

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_text
                    })

    return "I could not complete that request. Please try again."
