-- Respuestas de "¿cómo te fue?". Sin nombres ni ubicaciones: el celu se guarda como un código anónimo.
CREATE TABLE IF NOT EXISTS respuestas (
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  fecha   TEXT    NOT NULL,                 -- día de la pesca (AAAA-MM-DD)
  franja  INTEGER NOT NULL,                 -- hora de inicio de la franja (0, 3, … 21)
  spot    TEXT    NOT NULL,
  resp    TEXT    NOT NULL CHECK (resp IN ('pico', 'poco', 'nada')),
  n       INTEGER,                          -- puntaje que mostraba la web
  celu    TEXT    NOT NULL,                 -- código anónimo del celu
  creado  TEXT    NOT NULL,
  UNIQUE (celu, fecha, franja, spot)        -- una respuesta por celu, spot y franja (la última vale)
);
CREATE INDEX IF NOT EXISTS respuestas_celu_creado ON respuestas (celu, creado);
