import json
from typing import Optional


class MenuTool:
    def __init__(self):
        self.menu = [
            {
                "name": "Bruschette al pomodoro",
                "category": "antipasti",
                "price": 6,
                "description": "Pane tostato con pomodoro fresco, basilico e olio extravergine.",
                "tags": ["vegetariano", "vegano"],
            },
            {
                "name": "Tagliere della casa",
                "category": "antipasti",
                "price": 14,
                "description": "Selezione di salumi, formaggi e focaccia.",
                "tags": ["carne"],
            },
            {
                "name": "Risotto ai funghi",
                "category": "primi",
                "price": 13,
                "description": "Risotto cremoso con funghi porcini e prezzemolo.",
                "tags": ["vegetariano", "senza_glutine"],
            },
            {
                "name": "Spaghetti allo scoglio",
                "category": "primi",
                "price": 16,
                "description": "Pasta con cozze, vongole, gamberi e pomodorini.",
                "tags": ["pesce"],
            },
            {
                "name": "Parmigiana di melanzane",
                "category": "secondi",
                "price": 12,
                "description": "Melanzane, pomodoro, mozzarella e basilico.",
                "tags": ["vegetariano"],
            },
            {
                "name": "Filetto di branzino",
                "category": "secondi",
                "price": 18,
                "description": "Branzino alla griglia con verdure di stagione.",
                "tags": ["pesce", "senza_glutine"],
            },
            {
                "name": "Tiramisù",
                "category": "dolci",
                "price": 6,
                "description": "Dolce classico con mascarpone, caffè e cacao.",
                "tags": ["vegetariano"],
            },
            {
                "name": "Sorbetto al limone",
                "category": "dolci",
                "price": 5,
                "description": "Sorbetto fresco al limone.",
                "tags": ["vegetariano", "vegano", "senza_glutine"],
            },
        ]

    def get_menu_info(
        self,
        category: Optional[str] = None,
        dietary_preference: Optional[str] = None,
        dish_name: Optional[str] = None,
    ) -> str:
        category = (category or "").lower()
        dietary_preference = (dietary_preference or "").lower()
        dish_name = (dish_name or "").lower()

        results = []

        for item in self.menu:
            if category and category not in item["category"].lower():
                continue

            if dish_name and dish_name not in item["name"].lower():
                continue

            if dietary_preference and dietary_preference != "qualsiasi":
                if dietary_preference not in item["tags"]:
                    continue

            results.append(item)

        if not results:
            return json.dumps(
                {
                    "status": "not_found",
                    "message": "Non ho trovato piatti che rispettano questi criteri.",
                    "results": [],
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "status": "success",
                "message": f"Ho trovato {len(results)} piatti compatibili.",
                "results": results,
            },
            ensure_ascii=False,
        )


class AvailabilityTool:
    def __init__(self):
        self.available_times = [
            "19:00",
            "19:30",
            "20:00",
            "20:30",
            "21:00",
            "21:30",
            "22:00",
        ]

    def get_available_tables(self, date: str, time: str, people: int) -> str:
        if people <= 0:
            return json.dumps(
                {
                    "available": False,
                    "message": "Il numero di persone deve essere maggiore di zero.",
                    "alternatives": [],
                },
                ensure_ascii=False,
            )

        if people > 8:
            return json.dumps(
                {
                    "available": False,
                    "message": "Per gruppi superiori a 8 persone è necessario chiamare direttamente il ristorante.",
                    "alternatives": [],
                },
                ensure_ascii=False,
            )

        if time not in self.available_times:
            return json.dumps(
                {
                    "available": False,
                    "message": "L'orario richiesto non è tra quelli disponibili.",
                    "alternatives": self.available_times,
                },
                ensure_ascii=False,
            )

        if time == "20:30" and people >= 4:
            return json.dumps(
                {
                    "available": False,
                    "message": "Alle 20:30 non ci sono tavoli disponibili per questo numero di persone.",
                    "alternatives": ["19:30", "21:30"],
                },
                ensure_ascii=False,
            )

        if time == "21:00" and people >= 6:
            return json.dumps(
                {
                    "available": False,
                    "message": "Alle 21:00 non ci sono tavoli disponibili per gruppi da 6 o più persone.",
                    "alternatives": ["20:00", "22:00"],
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "available": True,
                "message": "Tavolo disponibile.",
                "date": date,
                "time": time,
                "people": people,
                "alternatives": [],
            },
            ensure_ascii=False,
        )


class BookingTool:
    def __init__(self, availability_tool: AvailabilityTool):
        self.availability_tool = availability_tool

    def book_table(
        self,
        date: str,
        time: str,
        people: int,
        customer_name: str,
        phone: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> str:
        availability_response = self.availability_tool.get_available_tables(
            date=date,
            time=time,
            people=people,
        )

        availability_data = json.loads(availability_response)

        if not availability_data.get("available"):
            return json.dumps(
                {
                    "status": "not_booked",
                    "message": "Non posso completare la prenotazione perché il tavolo non è disponibile.",
                    "reason": availability_data.get("message"),
                    "alternatives": availability_data.get("alternatives", []),
                },
                ensure_ascii=False,
            )

        booking_code = f"REST-{date.replace('-', '')}-{time.replace(':', '')}-{people}"

        return json.dumps(
            {
                "status": "booked",
                "message": "Prenotazione confermata.",
                "booking_code": booking_code,
                "restaurant": "Trattoria Aurora",
                "date": date,
                "time": time,
                "people": people,
                "customer_name": customer_name,
                "phone": phone,
                "notes": notes,
            },
            ensure_ascii=False,
        )