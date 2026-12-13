cd /mnt/d/progs/software-security/rgr/stand
docker compose -f docker-compose.yml down >/dev/null 2>&1
docker compose -f docker-compose.fixed.yml down >/dev/null 2>&1
docker ps --format '{{.Names}}' | grep rgr || echo "стенди зупинено (образи збережено)"
