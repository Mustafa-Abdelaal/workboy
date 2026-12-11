#!/bin/bash
# Re-import the 2023 dump into the local DB (drops every table first)
cd /home/mustafa/Projects/isupply-laravel-backend-poc
PW=$(grep '^DB_PASSWORD=' .env | cut -d= -f2-); DB=b74aaa72b5244fd5aa383f30ee0577ca; C=isupply-laravel-backend-poc-mysql-1
S=/tmp/claude-1000/s/853766622759/scratchpad
docker exec $C mysql -uroot -p"$PW" -N -e "SET SESSION group_concat_max_len=1000000; select concat('SET FOREIGN_KEY_CHECKS=0; DROP TABLE ', group_concat(concat('\`',table_name,'\`')), ';') from information_schema.tables where table_schema='$DB'" 2>/dev/null > $S/drop.sql
grep -q 'DROP TABLE `' $S/drop.sql && docker exec -i $C mysql -uroot -p"$PW" $DB < $S/drop.sql 2>&1 | grep -v Warning
docker exec $C mysql -uroot -p"$PW" -e "SET GLOBAL log_bin_trust_function_creators=1;" 2>&1 | grep -v Warning
( echo "SET FOREIGN_KEY_CHECKS=0; SET UNIQUE_CHECKS=0;"; cat /home/mustafa/old/Downloads/b4264192e0ac4c1690dbb8d568c01a3d.sql; echo "SET FOREIGN_KEY_CHECKS=1;" ) | docker exec -i $C mysql -uroot -p"$PW" --force $DB > $S/import.log 2>&1
echo "import errors: $(grep -c ERROR $S/import.log)"
docker exec $C mysql -uroot -p"$PW" -N -e "select count(*) from information_schema.tables where table_schema='$DB'" 2>&1 | grep -v Warning
