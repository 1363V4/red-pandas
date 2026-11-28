from pprint import pprint
from uuid import uuid4

# import faker
import red_pandas as rp

# fake = faker.Faker(locale="FR")

db = rp.Table("cards.csv")

# db.add([uuid4(), fake.name()])

# row = db.where("name", "Édith Mary")[0]

# pprint(db.index("name"))

print(db)
