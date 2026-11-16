local cursor = "0"
local usernames = {}
local seen = {}

repeat
    local batch = redis.call("SCAN", cursor, "MATCH", "radiocarbon:session:*", "TYPE", "hash")
    cursor = batch[1]
    for _, key in ipairs(batch[2]) do
        local username = redis.call("HGET", key, "username")
        if username and username ~= "" and not seen[username] then
            seen[username] = true
            table.insert(usernames, username)
        end
    end
until cursor == "0"

table.sort(usernames)
return usernames
