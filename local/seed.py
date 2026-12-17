"""Load sample orders into a deployed table: python local/seed.py <TableName>"""
import sys

import fixtures

fixtures.put_orders(sys.argv[1])
