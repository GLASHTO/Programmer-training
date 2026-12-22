from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    """Сокеты только оповещают; само состояние комнаты клиент берёт по HTTP."""

    def __init__(self) -> None:
        self._rooms: dict[int, dict[WebSocket, int]] = defaultdict(dict)

    def add(self, room_id: int, user_id: int, websocket: WebSocket) -> None:
        self._rooms[room_id][websocket] = user_id

    def remove(self, room_id: int, websocket: WebSocket) -> None:
        self._rooms[room_id].pop(websocket, None)
        if not self._rooms[room_id]:
            del self._rooms[room_id]

    def online(self, room_id: int) -> set[int]:
        return set(self._rooms[room_id].values()) if room_id in self._rooms else set()

    async def broadcast(self, room_id: int, event: str, **data) -> None:
        if room_id not in self._rooms:
            return
        for websocket in list(self._rooms[room_id]):
            try:
                await websocket.send_json({"event": event, **data})
            except Exception:  # соединение оборвалось; его уберёт обработчик сокета
                continue


manager = ConnectionManager()
