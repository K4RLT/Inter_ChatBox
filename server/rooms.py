# server/rooms.py
from fastapi import WebSocket
from typing import Dict, List


class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, dict] = {}

    def create_room(self, code: str, password: str = "") -> dict:
        self.rooms[code] = {
            "password": password,
            "connections": {}
        }
        return self.rooms[code]

    def validate_room(self, code: str, password: str = "") -> dict:
        if code not in self.rooms:
            return {"success": False, "error": "Room not found"}
        if self.rooms[code]["password"] and self.rooms[code]["password"] != password:
            return {"success": False, "error": "Wrong password"}
        return {"success": True}

    async def connect(self, websocket: WebSocket, room_code: str, username: str):
        await websocket.accept()
        if room_code not in self.rooms:
            await websocket.close()
            return
        self.rooms[room_code]["connections"][username] = websocket
        await self.broadcast(room_code, {
            "type": "system",
            "message": f"{username} joined the room"
        })

    def disconnect(self, websocket: WebSocket, room_code: str, username: str):
        if room_code in self.rooms:
            self.rooms[room_code]["connections"].pop(username, None)

    async def broadcast(self, room_code: str, message: dict, sender: str = None):
        if room_code not in self.rooms:
            return
        for username, connection in self.rooms[room_code]["connections"].items():
            if username != sender:
                await connection.send_json(message)