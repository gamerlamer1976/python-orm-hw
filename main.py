import os
import json
import sqlalchemy as sq
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from dotenv import load_dotenv

# Загрузка переменных окружения из .env файла
load_dotenv()

# Инициализация базового класса для декларативных моделей
Base = declarative_base()

# ==========================================
# Задание 1: Составление моделей классов ORM
# ==========================================

class Publisher(Base):
    __tablename__ = 'publisher'
    
    id = sq.Column(sq.Integer, primary_key=True)
    name = sq.Column(sq.String(length=100), nullable=False)
    
    # Отношение к книгам (один-ко-многим)
    books = relationship('Book', back_populates='publisher')

    def __str__(self):
        return f'Publisher {self.id}: {self.name}'


class Book(Base):
    __tablename__ = 'book'
    
    id = sq.Column(sq.Integer, primary_key=True)
    title = sq.Column(sq.String(length=150), nullable=False)
    id_publisher = sq.Column(sq.Integer, sq.ForeignKey('publisher.id'), nullable=False)
    
    publisher = relationship('Publisher', back_populates='books')
    stocks = relationship('Stock', back_populates='book')


class Shop(Base):
    __tablename__ = 'shop'
    
    id = sq.Column(sq.Integer, primary_key=True)
    name = sq.Column(sq.String(length=100), nullable=False)
    
    stocks = relationship('Stock', back_populates='shop')


class Stock(Base):
    __tablename__ = 'stock'
    
    id = sq.Column(sq.Integer, primary_key=True)
    id_book = sq.Column(sq.Integer, sq.ForeignKey('book.id'), nullable=False)
    id_shop = sq.Column(sq.Integer, sq.ForeignKey('shop.id'), nullable=False)
    count = sq.Column(sq.Integer, nullable=False)
    
    book = relationship('Book', back_populates='stocks')
    shop = relationship('Shop', back_populates='stocks')
    sales = relationship('Sale', back_populates='stock')


class Sale(Base):
    __tablename__ = 'sale'
    
    id = sq.Column(sq.Integer, primary_key=True)
    price = sq.Column(sq.Numeric(10, 2), nullable=False)
    date_sale = sq.Column(sq.DateTime, nullable=False)
    id_stock = sq.Column(sq.Integer, sq.ForeignKey('stock.id'), nullable=False)
    count = sq.Column(sq.Integer, nullable=False)
    
    stock = relationship('Stock', back_populates='sales')


# ==========================================
# Вспомогательные функции
# ==========================================

def create_tables(engine):
    """Удаляет старые и создает новые таблицы в БД."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


# ==========================================
# Задание 3: Заполнение БД тестовыми данными
# ==========================================

def load_fixtures(session, filepath):
    """
    Загружает данные из JSON-файла фикстур с использованием 
    паттерна, указанного в подсказке к заданию.
    """
    # Добавлен параметр encoding='utf-8' для корректного чтения кириллицы
    with open(filepath, 'r', encoding='utf-8') as fd:
        data = json.load(fd)

    for record in data:
        # Динамический выбор модели на основе значения ключа 'model'
        model_class = {
            'publisher': Publisher,
            'shop': Shop,
            'book': Book,
            'stock': Stock,
            'sale': Sale,
        }[record.get('model')]
        
        # Распаковка полей и создание экземпляра
        instance = model_class(id=record.get('pk'), **record.get('fields'))
        session.add(instance)
        
    session.commit()
    print("[INFO] Тестовые данные успешно загружены в БД.")


# ==========================================
# Задание 2: Выборка данных
# ==========================================

def get_shops_by_publisher(session, publisher_identifier):
    """
    Выполняет JOIN-запрос к БД и выводит факты покупок 
    книг целевого издателя.
    """
    # Формируем цепочку JOIN от Sale -> Stock -> Book -> Publisher и Stock -> Shop
    query = session.query(
        Book.title, 
        Shop.name, 
        Sale.price, 
        Sale.date_sale
    ).select_from(Sale)\
     .join(Stock, Sale.id_stock == Stock.id)\
     .join(Book, Stock.id_book == Book.id)\
     .join(Publisher, Book.id_publisher == Publisher.id)\
     .join(Shop, Stock.id_shop == Shop.id)

    # Определяем, передано ли число (ID) или строка (Имя)
    if publisher_identifier.isdigit():
        query = query.filter(Publisher.id == int(publisher_identifier))
    else:
        query = query.filter(Publisher.name == publisher_identifier)

    results = query.all()

    if not results:
        print("Данные по указанному издателю не найдены.")
        return

    # Вывод результатов с форматированием колонок (как на скриншоте)
    for title, shop_name, price, date_sale in results:
        # Форматирование даты в формат DD-MM-YYYY
        date_str = date_sale.strftime('%d-%m-%Y') if hasattr(date_sale, 'strftime') else str(date_sale)
        
        # ljust() используется для выравнивания столбцов
        print(f"{title.ljust(40)} | {shop_name.ljust(15)} | {str(price).ljust(5)} | {date_str}")


# ==========================================
# Главная точка входа
# ==========================================

if __name__ == '__main__':
    # Сборка DSN из переменных окружения
    DSN = f"{os.getenv('DB_DRIVER')}://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
    
    # Создание движка и сессии
    engine = sq.create_engine(DSN)
    Session = sessionmaker(bind=engine)
    session = Session()

    # Инициализация схемы и данных
    create_tables(engine)
    
    # Путь к фикстурам (убедитесь, что папка fixtures лежит рядом со скриптом)
    fixtures_path = os.path.join('fixtures', 'tests_data.json')
    if os.path.exists(fixtures_path):
        load_fixtures(session, fixtures_path)
    else:
        print(f"[WARNING] Файл {fixtures_path} не найден. Пропуск загрузки данных.")

    # Интерактивный запрос к пользователю (Задание 2)
    while True:
        pub_input = input("Введите имя или идентификатор издателя (или 'exit' для выхода): ")
        if pub_input.lower() == 'exit':
            break
        get_shops_by_publisher(session, pub_input)

    session.close()