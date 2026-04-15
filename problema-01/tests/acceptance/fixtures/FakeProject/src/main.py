import requests
import click
import os
import json
from collections import defaultdict


def fetch_data(url):
    response = requests.get(url)
    return response.json()


def process(data):
    result = defaultdict(list)
    for item in data:
        result[item["type"]].append(item)
    return result


@click.command()
@click.argument("url")
def main(url):
    data = fetch_data(url)
    processed = process(data)
    click.echo(json.dumps(processed))


if __name__ == "__main__":
    main()
