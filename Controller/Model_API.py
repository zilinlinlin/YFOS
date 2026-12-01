import json
import socket
import threading

from Controller.constants import SERVER_HOST, PORT_MODEL


class Model_API:
    def __init__(self, data_manager):
        self.data_manager = data_manager  # Team A's DataManager instance

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((SERVER_HOST, PORT_MODEL))

        self.running = True
        self._send_lock = threading.Lock()

        # Start listening thread
        self.listen_thread = threading.Thread(target=self.listen, daemon=True)
        self.listen_thread.start()

    def send_response(self, payload: dict):
        """Serialize a reply dictionary as newline-delimited JSON and send to Controller."""
        try:
            raw = (json.dumps(payload) + "\n").encode("utf-8")
            with self._send_lock:
                self.sock.sendall(raw)
        except OSError as e:
            print(f"Error sending response: {e}")

    def listen(self):
        """Buffer incoming TCP chunks until a newline delimiter arrives, then dispatch."""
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
                        command = json.loads(line)
                        self.handle_response(command)

            except (OSError, json.JSONDecodeError) as e:
                if self.running:
                    print(f"Error receiving data: {e}")
                break

        self.running = False

    def _to_dict(self, obj) -> dict:
        """Convert Team A's OOP objects (Customer, Invoice, User) or dicts into plain dicts."""
        if isinstance(obj, dict):
            return dict(obj)
        if hasattr(obj, "to_dict"):
            return obj.to_dict()
        if hasattr(obj, "__dict__"):
            return {k: v for k, v in obj.__dict__.items() if not k.startswith("_")}
        raise TypeError(f"Cannot serialize object of type {type(obj)}")

    def handle_response(self, command: dict):
        """Execute the Controller's command against Team A's Model and echo back req_id."""
        req_id = command.get("req_id")
        action = command.get("action")
        data = command.get("data", {})

        try:
            reply = self._execute_action(action, data)
        except Exception as e:
            reply = {"status": "error", "message": str(e)}

        # Always attach the exact req_id so the Controller wakes the right waiting thread
        reply["req_id"] = req_id
        self.send_response(reply)

    def _execute_action(self, action: str, data: dict) -> dict:
        """Map each Controller action string to Team A's DataManager methods."""
        # 1. Login (checks staff Users and Customer accounts)
        if action == "AUTHENTICATE":
            user = self.data_manager.authenticate(data.get("username"), data.get("password"))
            if not user:
                return {"status": "error", "message": "Invalid credentials."}
            return {"status": "ok", "user": self._to_dict(user)}

        # 2. Fetch all customers (with calculated balance included)
        if action == "GET_CUSTOMERS":
            customers = []
            for c in self.data_manager.get_all_customers():
                c_dict = self._to_dict(c)
                if "balance" not in c_dict:
                    c_dict["balance"] = self.data_manager.calculate_balance(c_dict["customer_id"])
                customers.append(c_dict)
            return {"status": "ok", "data": customers}

        # 3. Update editable fields of a customer
        if action == "UPDATE_CUSTOMER":
            success = self.data_manager.update_customer(
                data["customer_id"],
                data["new_details"],
            )
            if not success:
                return {"status": "error", "message": "Customer not found."}
            return {"status": "ok", "message": "Customer updated."}

        # 4. Fetch all invoices/transactions (enriched with customer_id for Controller RBAC filtering)
        if action == "GET_TRANSACTIONS":
            card_to_customer = {
                self._to_dict(card)["card_id"]: self._to_dict(card)["customer_id"]
                for card in self.data_manager.get_all_cards()
            }
            transactions = []
            for tx in self.data_manager.get_all_invoices():
                tx_dict = self._to_dict(tx)
                if "customer_id" not in tx_dict:
                    tx_dict["customer_id"] = card_to_customer.get(tx_dict.get("card_id"))
                transactions.append(tx_dict)
            return {"status": "ok", "data": transactions}

        # 5. List staff users (Admin screen)
        if action == "LIST_USERS":
            users = []
            for u in self.data_manager.get_all_users():
                u_dict = self._to_dict(u)
                users.append({"username": u_dict["username"], "role": u_dict["role"]})
            return {"status": "ok", "data": users}

        # 6. Apply monthly interest to negative balances (Part 6)
        if action == "APPLY_MONTHLY_INTEREST":
            rate_percent = data["rate_percent"]
            changes = self.data_manager.apply_monthly_interest(rate_percent)
            if not changes:
                return {
                    "status": "ok",
                    "message": "No customers have a negative balance - nothing to do.",
                    "changes": [],
                }
            return {
                "status": "ok",
                "message": f"Applied {rate_percent:g}% interest to {len(changes)} customers.",
                "changes": changes,
            }

        # 7. Fake data generation (Part 8)
        if action == "GENERATE_FAKE_CUSTOMERS":
            count = data["count"]
            tx_each = data["transactions_each"]
            self.data_manager.generate_fake_customers(count, tx_each)
            return {
                "status": "ok",
                "message": f"Added {count} customers with {tx_each} transactions each.",
            }

        if action == "GENERATE_FAKE_TRANSACTIONS":
            count = data["count"]
            self.data_manager.generate_fake_transactions(count)
            return {
                "status": "ok",
                "message": f"Added {count} transactions to existing cards.",
            }

        return {"status": "error", "message": f"Unknown model action: {action}"}

    def close(self):
        self.running = False

        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        self.sock.close()

        self.listen_thread.join(timeout=1)