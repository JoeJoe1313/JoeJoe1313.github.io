CREATE TABLE orders (id TEXT PRIMARY KEY, item TEXT, total_eur REAL, status TEXT);
INSERT INTO orders VALUES
    ('ORD-8817', 'Desk lamp', 49.0, 'processing'),
    ('ORD-8790', 'Office chair', 189.0, 'shipped');
