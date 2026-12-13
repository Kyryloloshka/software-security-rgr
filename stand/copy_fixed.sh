set -e
R=/mnt/d/progs/software-security/rgr
rm -rf "$R/fixed"
mkdir -p "$R/fixed"
cp -r "$R/target/app" "$R/fixed/app"
# прибираємо БД, щоб перебудова створила її наново тим самим seed
ls "$R/fixed/app"
