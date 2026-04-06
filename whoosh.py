import os
import shutil
from whoosh.index import create_in, open_dir, exists_in
from whoosh.fields import Schema, TEXT, ID, KEYWORD, DATETIME
from whoosh.qparser import QueryParser, MultifieldParser, FuzzyTermPlugin
from whoosh.writing import AsyncWriter
from datetime import datetime

class SearchEngine:
    def __init__(self, index_dir="index_dir"):
        self.index_dir = index_dir
        # 1. Schema: Определение структуры индекса
        self.schema = Schema(
            id=ID(stored=True, unique=True),
            path=ID(stored=True),
            content=TEXT(stored=True),
            tags=KEYWORD(stored=True, commas=True),
            created=DATETIME(stored=True)
        )
        self._init_index()

    def _init_index(self):
        if not os.path.exists(self.index_dir):
            os.mkdir(self.index_dir)
            create_in(self.index_dir, self.schema)
        elif not exists_in(self.index_dir):
            create_in(self.index_dir, self.schema)

    def add_documents(self, docs):
        """
        2. AsyncWriter: Асинхронная запись для повышения производительности.
        3. update_document: Замена документа, если ID уже существует.
        """
        ix = open_dir(self.index_dir)
        writer = AsyncWriter(ix)
        for doc in docs:
            writer.update_document(
                id=doc['id'],
                path=doc['path'],
                content=doc['content'],
                tags=doc['tags'],
                created=doc.get('created', datetime.now())
            )
        writer.commit()
        print(f"Добавлено/обновлено документов: {len(docs)}")

    def search(self, query_str, fuzzy=False):
        """
        4. MultifieldParser: Поиск сразу по контенту и тегам.
        5. FuzzyTermPlugin: Поддержка нечеткого поиска (опечаток).
        6. Highlighting: Выделение найденных фрагментов в тексте.
        """
        ix = open_dir(self.index_dir)
        
        # Настройка парсера
        parser = MultifieldParser(["content", "tags"], ix.schema)
        if fuzzy:
            parser.add_plugin(FuzzyTermPlugin())
        
        query = parser.parse(query_str)
        
        print(f"\nРезультаты по запросу: '{query_str}'")
        with ix.searcher() as searcher:
            # 7. limit: Ограничение выборки
            results = searcher.search(query, limit=10)
            
            if not results:
                print("Ничего не найдено.")
                # 8. didyoumean: Предложение исправленного варианта
                corrected = searcher.suggest("content", query_str)
                if corrected:
                    print(f"Возможно, вы имели в виду: {corrected}")
                return

            for hit in results:
                print(f"--- ID: {hit['id']} (Score: {hit.score:.2f}) ---")
                # 9. Highlights: Контекстный вывод найденного слова
                print(f"Path: {hit['path']}")
                print(f"Fragment: {hit.highlights('content')}\n")

def main():
    engine = SearchEngine()

    # Данные для индексации
    documents = [
        {
            "id": "1", "path": "/docs/manual.txt", 
            "content": "Python is a high-level programming language known for readability.",
            "tags": "python,code,docs"
        },
        {
            "id": "2", "path": "/docs/itertools.txt", 
            "content": "Whoosh is a library for indexing text and searching it efficiently.",
            "tags": "search,whoosh,library"
        },
        {
            "id": "3", "path": "/notes/idea.txt", 
            "content": "Developing a fast search engine requires efficient data structures.",
            "tags": "dev,idea"
        }
    ]

    engine.add_documents(documents)

    # Примеры поиска
    engine.search("python") # Обычный поиск
    engine.search("searhc", fuzzy=True) # Поиск с опечаткой (нечеткий)
    engine.search("engine") # Поиск с подсветкой (highlighting)

if __name__ == "__main__":
    main()
