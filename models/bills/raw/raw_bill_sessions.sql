{# 取得した議案 (shugiin._source.bill_sessions)。pipelines が書いた項目をそのまま読む。日付は和暦の文字列のまま #}

select * exclude (_unit)
from {{ source('source', 'bill_sessions') }}
