import argparse
from contextlib import closing

import rich

from anthropic import Anthropic


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the results of a completed message batch.")
    parser.add_argument("batch_id", help="Message batch ID, for example msgbatch_123")
    args = parser.parse_args()

    with Anthropic() as client, closing(client.messages.batches.results(args.batch_id)) as results:
        for result in results:
            rich.print(result)


if __name__ == "__main__":
    main()
