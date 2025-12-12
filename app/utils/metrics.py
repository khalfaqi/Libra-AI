from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    'book_assistant_requests_total',
    'Total requests to book assistant',
    ['method', 'endpoint']
)

REQUEST_DURATION = Histogram(
    'book_assistant_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint']
)