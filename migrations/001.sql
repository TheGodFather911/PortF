CREATE TABLE IF NOT EXISTS categories(id TEXT PRIMARY KEY, fr TEXT NOT NULL, ar TEXT NOT NULL);
INSERT OR IGNORE INTO categories VALUES ('cours','Cours magistraux','المحاضرات'),('td','Travaux dirigés','الأعمال الموجهة'),('exam','Examens et corrigés','الامتحانات والتصحيحات');
CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, category TEXT REFERENCES categories(id), fr TEXT NOT NULL, ar TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY, item INTEGER NOT NULL REFERENCES items(id), pdf BLOB NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS events(channel TEXT, event TEXT, reply TEXT NOT NULL, PRIMARY KEY(channel,event));
