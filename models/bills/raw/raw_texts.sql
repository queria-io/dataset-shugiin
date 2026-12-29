{# 取得した議案の本文 (shugiin._source.texts)。pipelines が書いた項目をそのまま読む #}

select * exclude (_unit)
from {{ source('source', 'texts') }}
