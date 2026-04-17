import datetime
import hashlib
import json
import logging
import uuid
import scoring
from argparse import ArgumentParser
from email.message import Message
from http.server import BaseHTTPRequestHandler, HTTPServer

from constants import (
    SALT, ADMIN_LOGIN, ADMIN_SALT, OK, BAD_REQUEST, FORBIDDEN,
    NOT_FOUND, INVALID_REQUEST, INTERNAL_ERROR, ERRORS
)
from fields import ValidationError
from request_models import (
    MethodRequest, OnlineScoreRequest, ClientsInterestsRequest
)

def check_auth(request: MethodRequest) -> bool:
    """Проверка токена авторизации."""
    if request.is_admin:
        msg = (datetime.datetime.now().strftime("%Y%m%d%H") + 
               ADMIN_SALT).encode("utf-8")
    else:
        acc = request.account or ""
        login = request.login or ""
        msg = (acc + login + SALT).encode("utf-8")
    return hashlib.sha512(msg).hexdigest() == request.token

def handle_online_score(req, ctx, settings):
    """Метод online_score: расчет скоринга."""
    score_req = OnlineScoreRequest(req.arguments)
    if not score_req.is_valid():
        return score_req.errors(), INVALID_REQUEST
    try:
        score_req.validate_logic()
    except ValidationError as e:
        return str(e), INVALID_REQUEST

    ctx["has"] = [f for f in score_req._fields 
                  if getattr(score_req, f) is not None]
    
    if req.is_admin:
        return {"score": 42}, OK
    
    score = scoring.get_score(
        phone=score_req.phone, email=score_req.email, 
        birthday=score_req.birthday, gender=score_req.gender, 
        first_name=score_req.first_name, last_name=score_req.last_name
    )
    return {"score": score}, OK

def handle_clients_interests(req, ctx, settings):
    """Метод clients_interests: список интересов по ID."""
    int_req = ClientsInterestsRequest(req.arguments)
    if not int_req.is_valid():
        return int_req.errors(), INVALID_REQUEST
    
    ctx["nclients"] = len(int_req.client_ids)
    response = {str(cid): scoring.get_interests(cid) 
                for cid in int_req.client_ids}
    return response, OK

def method_handler(request, ctx, settings=None):
    """Главный роутер методов."""
    body = request.get("body", {})
    if not body:
        return ERRORS[INVALID_REQUEST], INVALID_REQUEST
    
    req = MethodRequest(body)
    if not req.is_valid():
        return req.errors(), INVALID_REQUEST
    
    if not check_auth(req):
        return ERRORS[FORBIDDEN], FORBIDDEN

    methods = {
        "online_score": handle_online_score,
        "clients_interests": handle_clients_interests
    }

    if req.method not in methods:
        return ERRORS[NOT_FOUND], NOT_FOUND

    return methods[req.method](req, ctx, settings)

class MainHTTPHandler(BaseHTTPRequestHandler):
    """Обработчик HTTP POST запросов."""
    router = {"method": method_handler}

    def get_request_id(self, headers: Message) -> str:
        return headers.get("HTTP_X_REQUEST_ID", uuid.uuid4().hex)

    def do_POST(self) -> None:
        response, code = {}, OK
        context = {"request_id": self.get_request_id(self.headers)}
        try:
            content_len = int(self.headers.get("Content-Length", 0))
            data_string = self.rfile.read(content_len)
            request = json.loads(data_string)
        except Exception:
            code = BAD_REQUEST
            request = None

        if request:
            path = self.path.strip("/")
            logging.info(f"{self.path}: {data_string} {context['request_id']}")
            if path in self.router:
                try:
                    response, code = self.router[path](
                        {"body": request, "headers": self.headers}, context
                    )
                except Exception as e:
                    logging.exception(f"Unexpected error: {e}")
                    code = INTERNAL_ERROR
            else:
                code = NOT_FOUND

        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        
        result = {"code": code}
        if code in ERRORS:
            result["error"] = response or ERRORS.get(code)
        else:
            result["response"] = response

        logging.info(f"{context['request_id']} - {code}")
        self.wfile.write(json.dumps(result).encode("utf-8"))

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("-p", "--port", type=int, default=8080)
    parser.add_argument("-l", "--log", default=None)
    args = parser.parse_args()
    logging.basicConfig(
        filename=args.log, level=logging.INFO,
        format="[%(asctime)s] %(levelname).1s %(message)s", 
        datefmt="%Y.%m.%d %H:%M:%S"
    )
    server = HTTPServer(("localhost", args.port), MainHTTPHandler)
    logging.info(f"Starting server at {args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
