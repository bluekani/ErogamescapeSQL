SELECT
    gl.gamename AS ゲーム名,
    gm.category AS カテゴリ,
    ml.name AS 曲名,
    STRING_AGG(cl.name, '＆' ORDER BY cl.name ASC) AS 歌手
FROM
    game_music gm
LEFT JOIN
    musiclist ml ON gm.music = ml.id
LEFT JOIN
    gamelist gl ON gm.game = gl.id
LEFT JOIN
    singer sg ON gm.music = sg.music
LEFT JOIN
    createrlist cl ON sg.creater = cl.id
WHERE
    gl.gamename ILIKE '%夜明け前より瑠璃色な%'
GROUP BY
    gl.id, gl.gamename, gm.category, ml.name
ORDER BY
    gl.sellday ASC, ml.name ASC;
