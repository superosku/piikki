import json


def send_json(client, method, url, data, **kwargs):
    return client.open(
        url,
        method=method,
        data=data if isinstance(data, str) else json.dumps(data),
        content_type='application/json',
        **kwargs
    )
