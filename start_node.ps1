param(
    [Parameter(Mandatory=$true)][int]$Node
)

switch ($Node) {
    1 { docker exec -it laba3-node1-1 python -m chat.main --ip 10.10.77.11 --name Eugene }
    2 { docker exec -it laba3-node2-1 python -m chat.main --ip 10.10.77.12 --name Name2 }
    3 { docker exec -it laba3-node3-1 python -m chat.main --ip 10.10.77.13 --name Name3 }
    default { Write-Host "Чето не то" }
}
