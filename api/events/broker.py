import pika


SHIPMENT_QUEUE = "shipment.received"
RETRY_DELAY = 2


def connection_parameters(rabbitmq_url: str) -> pika.URLParameters:
    parameters = pika.URLParameters(rabbitmq_url)
    parameters.socket_timeout = 5
    parameters.stack_timeout = 10
    parameters.blocked_connection_timeout = 10
    parameters.heartbeat = 30
    return parameters
