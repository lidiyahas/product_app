from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pymysql

app = FastAPI()

app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

def not_found(thing: str):
  raise HTTPException(status_code=404, detail=f"{thing} not found")

def get_db():
  return pymysql.connect(
    host="localhost",
    user="root",
    password="",
    database="product_api",
    cursorclass=pymysql.cursors.DictCursor,
)

class Product(BaseModel):
  id: int | None = None
  title: str
  description: str
  price: float
  rating: float
  thumbnail: str

class Products:
  db = get_db()

  @classmethod
  def all(cls):
    with cls.db.cursor() as cursor:
      cursor.execute("SELECT * FROM products")
      items = cursor.fetchall()
    return [Product(**item) for item in items]

  @classmethod
  def get(cls, id: int):
    with cls.db.cursor() as cursor:
      cursor.execute("SELECT * FROM products WHERE id = %s", (id,))
      item = cursor.fetchone()
    if item:
      return Product(**item)

  @classmethod
  def add(cls, item: Product):
    with cls.db.cursor() as cursor:
      cursor.execute(
        "INSERT INTO products VALUES (NULL, %s, %s, %s, %s, %s)",
        (item.title, item.description, item.price, item.rating, item.thumbnail),
      )
      cls.db.commit()
      item.id = cursor.lastrowid
    return item

  @classmethod
  def replace(cls, id: int, item: Product):
    with cls.db.cursor() as cursor:
      affected_rows = cursor.execute(
        """
        UPDATE products SET title = %s, description = %s,
          price = %s, rating = %s, thumbnail = %s WHERE id = %s
        """,
        (item.title, item.description, item.price, item.rating, item.thumbnail, id),
      )
      cls.db.commit()
    if affected_rows > 0:
      item.id = id
      return item

  @classmethod
  def delete(cls, id: int):
    with cls.db.cursor() as cursor:
      affected_rows = cursor.execute("DELETE FROM products WHERE id = %s", (id,))
      cls.db.commit()
    return affected_rows > 0

@app.get("/products")
async def get_products(skip: int = 0, limit: int = 10):
  products = Products.all()
  return {
    "products": products[skip:skip + limit],
    "total": len(products),
    "skip": skip,
    "limit": limit,
  }

@app.get("/products/{id}")
async def get_product(id: int):
  return Products.get(id) or not_found("Product")

@app.post("/products", status_code=201)
async def post_product(product: Product):
  return Products.add(product) or not_found("Product")

@app.put("/products/{id}")
async def put_product(id: int, product: Product):
  return Products.replace(id, product) or not_found("Product")

@app.delete("/products/{id}")
async def delete_product(id: int):
  return {"message": "Product deleted"} if Products.delete(id) else not_found("Product")