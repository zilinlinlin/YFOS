import json
import socket
import threading
import uuid

from Controller.constants import SERVER_HOST, PORT_VIEW


class View_API:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((SERVER_HOST, PORT_VIEW))

        self.running = True
        self.current_user = None  # Populated on authenticate(), cleared on logout()

        # Maps req_id -> {"event": threading.Event, "response": dict | None}
        self._pending = {}
        self._pending_lock = threading.Lock()
        self._send_lock = threading.Lock()

        # Start background listening thread
        self.listen_thread = threading.Thread(target=self.listen, daemon=True)
        self.listen_thread.start()

    # ---------- Socket Transport & Request/Response Matching ----------

    def send_request(self, action: str, data: dict = None, timeout: float = 5.0) -> dict:
        """Send a JSON command to the Controller and wait for its matching reply."""
        req_id = str(uuid.uuid4())
        event = threading.Event()

        with self._pending_lock:
            self._pending[req_id] = {"event": event, "response": None}

        payload = {
            "req_id": req_id,
            "action": action,
            "data": data or {},
        }

        try:
            raw = (json.dumps(payload) + "\n").encode("utf-8")
            with self._send_lock:
                self.sock.sendall(raw)
        except OSError as e:
            with self._pending_lock:
                self._pending.pop(req_id, None)
            return {"status": "error", "message": f"Socket send error: {e}"}

        # Wait until handle_response() receives the reply with the same req_id
        completed = event.wait(timeout=timeout)
        with self._pending_lock:
            entry = self._pending.pop(req_id, None)

        if not completed or not entry or entry["response"] is None:
            return {"status": "error", "message": "Request timed out waiting for Controller."}

        return entry["response"]

    def listen(self):
        """Read newline-delimited JSON messages from the Controller."""
        buffer = ""
        while self.running:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    print("Controller disconnected")
                    break

                buffer += chunk.decode("utf-8")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.strip():
                        self.handle_response(json.loads(line))

            except (OSError, json.JSONDecodeError) as e:
                if self.running:
                    print(f"Error receiving data: {e}")
                break

        self.running = False

    def handle_response(self, response: dict):
        """Wake up the send_request() call waiting on this req_id."""
        req_id = response.get("req_id")
        with self._pending_lock:
            entry = self._pending.get(req_id)
            if entry:
                entry["response"] = response
                entry["event"].set()

    def close(self):
        self.running = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()
        self.listen_thread.join(timeout=1)

    # ---------- login (Matches DemoClient) ----------

    def authenticate(self, username: str, password: str):
        """Returns the role string if valid, otherwise None."""
        res = self.send_request("AUTHENTICATE", {"username": username, "password": password})
        if res.get("status") == "ok" and res.get("user"):
            self.current_user = res["user"]
            return self.current_user.get("role")
        return None

    def logout(self):
        self.send_request("LOGOUT")
        self.current_user = None

    # ---------- permissions (Matches DemoClient for UI state) ----------

    def can_edit_customer(self, customer: dict) -> bool:
        if not self.current_user:
            return False
        role = self.current_user.get("role")
        if role == "Admin":
            return True
        if role == "CityDirector":
            return customer.get("city") == self.current_user.get("city")
        if role == "Manager":
            return customer.get("customer_id") in self.current_user.get("assigned", [])
        return False

    # ---------- customers ----------

    def get_customers(self) -> list:
        res = self.send_request("GET_CUSTOMERS")
        if res.get("status") == "ok":
            return res.get("data", [])
        return []

    def update_customer(self, customer_id: str, new_details: dict) -> tuple:
        """Returns (success: bool, message: str)."""
        res = self.send_request("UPDATE_CUSTOMER", {
            "customer_id": customer_id,
            "new_details": new_details,
        })
        return (res.get("status") == "ok", res.get("message", "Unknown error."))

    # ---------- transactions ----------

    def get_transactions(self) -> list:
        res = self.send_request("GET_TRANSACTIONS")
        if res.get("status") == "ok":
            return res.get("data", [])
        return []

    # ---------- statistics ----------

    def get_statistics(self) -> dict:
        res = self.send_request("GET_STATISTICS")
        if res.get("status") == "ok":
            return res.get("data", {
                "transactions_per_city": {},
                "balance_per_city": {},
                "transactions_by_type": {},
            })
        return {
            "transactions_per_city": {},
            "balance_per_city": {},
            "transactions_by_type": {},
        }

    # ---------- users (Admin only) ----------

    def list_users(self) -> list:
        res = self.send_request("LIST_USERS")
        if res.get("status") == "ok":
            return res.get("data", [])
        return []

    # ---------- admin tools (Admin only) ----------

    def apply_monthly_interest(self, rate_percent: float) -> tuple:
        """Returns (success: bool, message: str, changes: list[dict])."""
        res = self.send_request("APPLY_MONTHLY_INTEREST", {"rate_percent": rate_percent})
        return (
            res.get("status") == "ok",
            res.get("message", "Unknown error."),
            res.get("changes", []),
        )

    def generate_fake_customers(self, count: int, transactions_each: int) -> tuple:
        """Returns (success: bool, message: str)."""
        res = self.send_request("GENERATE_FAKE_CUSTOMERS", {
            "count": count,
            "transactions_each": transactions_each,
        })
        return (res.get("status") == "ok", res.get("message", "Unknown error."))

    def generate_fake_transactions(self, count: int) -> tuple:
        """Returns (success: bool, message: str)."""
        res = self.send_request("GENERATE_FAKE_TRANSACTIONS", {"count": count})
        return (res.get("status") == "ok", res.get("message", "Unknown error."))

    # ---------- chatbot ----------

    def send_chat_message(self, message: str) -> str:
        res = self.send_request("CHAT_MESSAGE", {"message": message})
        if res.get("status") == "ok":
            return res.get("reply", "")
        return res.get("message", "Chat service unavailable.")

