import json
import os
from datetime import datetime, timedelta

import chainlit as cl
from dotenv import load_dotenv
from openai import OpenAI

from ristorante_function_calling.tools import (
    AvailabilityTool,
    BookingTool,
    MenuTool,
)


load_dotenv()

OPENAI_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_KEY:
    raise ValueError(
        "OPENAI_API_KEY non trovata. Controlla il file .env."
    )

client = OpenAI(api_key=OPENAI_KEY)

menu_tool = MenuTool()
availability_tool = AvailabilityTool()
booking_tool = BookingTool(availability_tool)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_menu_info",
            "description": "Ottiene informazioni sui piatti del menu del ristorante.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Categoria del menu, per esempio antipasti, primi, secondi, dolci.",
                    },
                    "dietary_preference": {
                        "type": "string",
                        "description": "Preferenza alimentare dell'utente.",
                        "enum": [
                            "vegetariano",
                            "vegano",
                            "senza_glutine",
                            "pesce",
                            "carne",
                            "qualsiasi",
                        ],
                    },
                    "dish_name": {
                        "type": "string",
                        "description": "Nome del piatto specifico, se l'utente lo cita.",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_available_tables",
            "description": "Controlla se ci sono tavoli disponibili per una certa data, ora e numero di persone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Data richiesta in formato YYYY-MM-DD.",
                    },
                    "time": {
                        "type": "string",
                        "description": "Orario richiesto in formato HH:MM.",
                    },
                    "people": {
                        "type": "integer",
                        "description": "Numero di persone.",
                    },
                },
                "required": ["date", "time", "people"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "book_table",
            "description": "Prenota un tavolo al ristorante.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "Data della prenotazione in formato YYYY-MM-DD.",
                    },
                    "time": {
                        "type": "string",
                        "description": "Orario della prenotazione in formato HH:MM.",
                    },
                    "people": {
                        "type": "integer",
                        "description": "Numero di persone.",
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "Nome della persona che prenota.",
                    },
                    "phone": {
                        "type": "string",
                        "description": "Numero di telefono del cliente, se disponibile.",
                    },
                    "notes": {
                        "type": "string",
                        "description": "Note o preferenze, per esempio tavolo tranquillo, allergie, compleanno.",
                    },
                },
                "required": ["date", "time", "people", "customer_name"],
            },
        },
    },
]


def handle_tool_call(tool_call) -> str:
    function_name = tool_call.function.name
    function_args = json.loads(tool_call.function.arguments or "{}")

    print("*" * 80)
    print("Function name:", function_name)
    print("Function args:", function_args)
    print("*" * 80)

    if function_name == "get_menu_info":
        result = menu_tool.get_menu_info(**function_args)

    elif function_name == "get_available_tables":
        result = availability_tool.get_available_tables(**function_args)

    elif function_name == "book_table":
        result = booking_tool.book_table(**function_args)

    else:
        result = json.dumps(
            {
                "status": "error",
                "message": f"Funzione non riconosciuta: {function_name}",
            },
            ensure_ascii=False,
        )

    print("Function result:", result)
    print("*" * 80)

    return result


def llm(messages):
    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )

    return completion


def get_today_context() -> str:
    today = datetime.today()
    tomorrow = today + timedelta(days=1)
    after_tomorrow = today + timedelta(days=2)

    return (
        f"Oggi è {today.strftime('%Y-%m-%d')}. "
        f"Domani è {tomorrow.strftime('%Y-%m-%d')}. "
        f"Dopodomani è {after_tomorrow.strftime('%Y-%m-%d')}."
    )


@cl.on_chat_start
async def on_chat_start():
    date_context = get_today_context()

    cl.user_session.set(
        "messages",
        [
            {
                "role": "system",
                "content": f"""
Sei l'assistente virtuale della Trattoria Aurora.

Il tuo compito è aiutare gli utenti a:
- consultare il menu
- trovare piatti vegetariani, vegani o senza glutine
- controllare la disponibilità dei tavoli
- prenotare un tavolo

Contesto data:
{date_context}

Regole:
- Rispondi sempre in italiano.
- Se l'utente usa parole come "oggi", "domani" o "dopodomani", convertile in formato YYYY-MM-DD.
- Per informazioni sui piatti usa la funzione get_menu_info.
- Per controllare la disponibilità usa la funzione get_available_tables.
- Per prenotare usa la funzione book_table.
- Per prenotare servono sempre data, orario, numero di persone e nome cliente.
- Se manca un dato necessario per prenotare, chiedilo all'utente invece di inventarlo.
- Non inventare disponibilità o piatti non presenti nei risultati delle funzioni.
- Se una funzione restituisce alternative, proponile all'utente in modo chiaro.
""",
            }
        ],
    )

    await cl.Message(
        author="Restaurant Assistant",
        content=(
            "Benvenuto alla Trattoria Aurora.\n\n"
            "Puoi chiedermi informazioni sul menu, controllare la disponibilità "
            "o prenotare un tavolo."
        ),
    ).send()


@cl.on_message
async def main(message: cl.Message):
    user_message = message.content

    messages = cl.user_session.get("messages", [])

    messages.append(
        {
            "role": "user",
            "content": user_message,
        }
    )

    final_answer = None

    while True:
        completion = llm(messages)

        response_message = completion.choices[0].message
        tool_calls = response_message.tool_calls

        if response_message.refusal:
            final_answer = "Non posso gestire questa richiesta."
            messages.append(
                {
                    "role": "assistant",
                    "content": final_answer,
                }
            )
            break

        if tool_calls:
            messages.append(response_message.model_dump(exclude_none=True))

            for tool_call in tool_calls:
                function_response = handle_tool_call(tool_call)

                messages.append(
                    {
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": tool_call.function.name,
                        "content": function_response,
                    }
                )

            continue

        final_answer = response_message.content

        messages.append(
            {
                "role": "assistant",
                "content": final_answer,
            }
        )

        break

    cl.user_session.set("messages", messages)

    await cl.Message(
        author="Restaurant Assistant",
        content=final_answer,
    ).send()