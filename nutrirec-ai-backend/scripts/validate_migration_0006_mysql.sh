#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MYSQL_BIN="${MYSQL_BIN:-/opt/homebrew/opt/mysql@8.4/bin}"
MYSQLD="$MYSQL_BIN/mysqld"
MYSQL="$MYSQL_BIN/mysql"
MYSQLADMIN="$MYSQL_BIN/mysqladmin"
PORT="${MYSQL_TEST_PORT:-33317}"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/nutrirec-mysql-0006.XXXXXX")"
SOCKET="$TMP/mysql.sock"
PID="$TMP/mysql.pid"
DB="nutrirec_mig_0006_test"

cleanup() {
  if [[ -S "$SOCKET" ]]; then "$MYSQLADMIN" --protocol=socket --socket="$SOCKET" -uroot shutdown >/dev/null 2>&1 || true; fi
  [[ -n "${SERVER_PID:-}" ]] && wait "$SERVER_PID" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT

for bin in "$MYSQLD" "$MYSQL" "$MYSQLADMIN"; do
  [[ -x "$bin" ]] || { echo "Missing executable: $bin" >&2; exit 2; }
done

"$MYSQLD" --no-defaults --initialize-insecure --basedir="$(dirname "$(dirname "$MYSQLD")")" --datadir="$TMP/data" --user="$(id -un)" >/dev/null
"$MYSQLD" --no-defaults --basedir="$(dirname "$(dirname "$MYSQLD")")" --datadir="$TMP/data" --socket="$SOCKET" --pid-file="$PID" --port="$PORT" --bind-address=127.0.0.1 --skip-networking=0 --user="$(id -un)" >"$TMP/mysqld.log" 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 60); do
  if "$MYSQLADMIN" --protocol=socket --socket="$SOCKET" -uroot ping >/dev/null 2>&1; then break; fi
  sleep 1
done
"$MYSQLADMIN" --protocol=socket --socket="$SOCKET" -uroot ping >/dev/null
"$MYSQL" --protocol=socket --socket="$SOCKET" -uroot -e "CREATE DATABASE \`$DB\` CHARACTER SET utf8mb4;"
export DATABASE_URL="mysql+pymysql://root@localhost/$DB?unix_socket=$SOCKET"
cd "$ROOT"
PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
"$PYTHON" -m alembic upgrade 0005
"$MYSQL" --protocol=socket --socket="$SOCKET" -uroot "$DB" <<'SQL'
SET @target_id = (SELECT id_target FROM target_kalori WHERE nama_kategori='Rendah');
SET @prioritas_id = (SELECT id_prioritas FROM prioritas_nutrisi WHERE nama_prioritas='Protein');
INSERT INTO alergen (nama_alergen, kata_kunci) VALUES ('Uji', 'uji');
SET @alergen_id = LAST_INSERT_ID();
INSERT INTO makanan (nama_makanan, deskripsi_porsi, sumber_data) VALUES ('Uji', 'Porsi uji', 'fixture');
SET @makanan_id = LAST_INSERT_ID();
INSERT INTO informasi_gizi (id_makanan, kalori, karbohidrat, lemak, protein) VALUES (@makanan_id, 100, 10, 2, 5);
INSERT INTO kandungan_alergen (id_makanan, id_alergen) VALUES (@makanan_id, @alergen_id);
INSERT INTO riwayat_rekomendasi (session_id, permintaan, hasil) VALUES ('00000000-0000-4000-8000-000000000001', JSON_OBJECT('synthetic', true), JSON_OBJECT('synthetic', true));
SQL
"$PYTHON" -m alembic upgrade 0006
"$MYSQL" --protocol=socket --socket="$SOCKET" -uroot -N "$DB" -e "SELECT COUNT(*)=6 FROM information_schema.tables WHERE table_schema='$DB' AND table_name IN ('makanan','informasi_gizi','alergen','kandungan_alergen','target_kalori','prioritas_nutrisi'); SELECT COUNT(*)=0 FROM information_schema.tables WHERE table_schema='$DB' AND table_name='riwayat_rekomendasi'; SELECT (SELECT COUNT(*) FROM makanan WHERE nama_makanan='Uji')=1 AND (SELECT COUNT(*) FROM informasi_gizi JOIN makanan USING(id_makanan) WHERE makanan.nama_makanan='Uji')=1 AND (SELECT COUNT(*) FROM alergen WHERE nama_alergen='Uji')=1 AND (SELECT COUNT(*) FROM kandungan_alergen JOIN makanan USING(id_makanan) WHERE makanan.nama_makanan='Uji')=1 AND (SELECT COUNT(*) FROM target_kalori WHERE nama_kategori='Rendah')=1 AND (SELECT COUNT(*) FROM prioritas_nutrisi WHERE nama_prioritas='Protein')=1;" | awk 'NF && $0 != 1 { bad=1 } END { if (NR != 3 || bad) exit 1 }' || { echo 'Post-upgrade verification failed' >&2; exit 1; }
"$PYTHON" -m alembic downgrade 0005
"$MYSQL" --protocol=socket --socket="$SOCKET" -uroot -N "$DB" -e "SELECT COUNT(*)=1 FROM information_schema.tables WHERE table_schema='$DB' AND table_name='riwayat_rekomendasi'; SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='$DB' AND table_name='riwayat_rekomendasi' AND index_name='ix_riwayat_session_dibuat'; SELECT COUNT(*)=0 FROM riwayat_rekomendasi;" | awk 'NF { if (NR==1 && $0!=1 || NR==2 && $0!=2 || NR==3 && $0!=1) bad=1; count++ } END { if (count != 3 || bad) exit 1 }' || { echo 'Post-downgrade structure verification failed' >&2; exit 1; }
"$PYTHON" -m alembic upgrade 0006
"$MYSQL" --protocol=socket --socket="$SOCKET" -uroot -N "$DB" -e "SELECT COUNT(*)=0 FROM information_schema.tables WHERE table_schema='$DB' AND table_name='riwayat_rekomendasi';" | awk 'NF { if ($0 != 1) bad=1; count++ } END { if (count != 1 || bad) exit 1 }' || { echo 'Final upgrade verification failed' >&2; exit 1; }
echo "PASS: MySQL 8.x disposable upgrade/downgrade/upgrade; six domain tables/data preserved; history data lost and schema recreated empty on downgrade."
