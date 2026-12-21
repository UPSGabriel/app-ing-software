# Diagrama de clases y responsabilidades

El diagrama muestra la separación exigida entre Controller/Router, Service, Repository y Model. Los routers traducen HTTP, los servicios aplican reglas, los repositorios encapsulan consultas y los modelos representan persistencia. Los elementos Router se muestran como componentes conceptuales porque en FastAPI se implementan mediante funciones y APIRouter, no como clases Python.

~~~mermaid
classDiagram
    class CatalogRouter
    class CatalogService
    class CategoryRepository
    class ProductRepository
    class Category
    class Product

    class SalesRouter
    class SalesService
    class SalesRepository
    class Sale
    class SaleDetail
    class Payment
    class Promotion

    class CashRouter
    class CashService
    class CashRepository
    class CashShift
    class CashMovement

    class PurchaseRouter
    class PurchaseService
    class PurchaseRepository
    class Purchase
    class PurchaseDetail
    class Supplier

    class InventoryRouter
    class InventoryService
    class InventoryRepository
    class InventoryLot
    class InventoryMovement

    class CustomerRouter
    class CustomerService
    class CustomerRepository
    class Customer

    CatalogRouter --> CatalogService
    CatalogService --> CategoryRepository
    CatalogService --> ProductRepository
    CategoryRepository --> Category
    ProductRepository --> Product

    SalesRouter --> SalesService
    SalesService --> SalesRepository
    SalesService --> CashShift
    SalesService --> InventoryLot
    SalesService --> InventoryMovement
    SalesService --> Sale
    SalesService --> SaleDetail
    SalesService --> Payment
    SalesService --> Promotion

    CashRouter --> CashService
    CashService --> CashRepository
    CashRepository --> CashShift
    CashService --> CashMovement

    PurchaseRouter --> PurchaseService
    PurchaseService --> PurchaseRepository
    PurchaseService --> Supplier
    PurchaseService --> Purchase
    PurchaseService --> PurchaseDetail
    PurchaseService --> InventoryLot
    PurchaseService --> InventoryMovement

    InventoryRouter --> InventoryService
    InventoryService --> InventoryRepository
    InventoryRepository --> InventoryLot
    InventoryRepository --> InventoryMovement

    CustomerRouter --> CustomerService
    CustomerService --> CustomerRepository
    CustomerRepository --> Customer
~~~

## Responsabilidades

| Capa | Responsabilidad | No debe hacer |
|---|---|---|
| Router/Controller | recibir HTTP, validar esquema, devolver status code | ejecutar SQL o calcular reglas del negocio |
| Service | validar reglas, autorizar, coordinar transacciones | construir respuestas HTTP directamente |
| Repository | consultas y persistencia | decidir permisos o políticas del negocio |
| Model | entidades, relaciones y restricciones | depender de FastAPI o de la interfaz |

## Patrones aplicados

- Repository para encapsular el acceso a PostgreSQL.
- Service Layer para concentrar reglas de negocio.
- Dependency Injection de FastAPI para sesión y autorización.
- Unit of Work mediante la sesión SQLAlchemy y transacciones explícitas.
- DTO/Schema con Pydantic para separar entidades de contratos HTTP.
