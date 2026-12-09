{# 1 行 = 1 件の議案。番号のある議案について、最後に審議した国会の行を残す。
   取得するのは新しい国会回次だけなので、これまでの回次をためている bill_sessions から作る #}
select
    bill_type,
    submitted_session,
    bill_number,
    title,
    session as last_session,
    status,
    submitter,
    submitter_groups,
    submitters,
    house_of_representatives_received_date,
    house_of_representatives_committee,
    house_of_representatives_committee_result,
    house_of_representatives_plenary_decided_date,
    house_of_representatives_plenary_result,
    house_of_representatives_vote,
    house_of_representatives_yes_groups,
    house_of_representatives_no_groups,
    house_of_councillors_received_date,
    house_of_councillors_committee,
    house_of_councillors_committee_result,
    house_of_councillors_plenary_decided_date,
    house_of_councillors_plenary_result,
    promulgated_date,
    law_number,
    law_num,
    source_url,
    text_list_url
from {{ ref('bill_sessions') }}
where bill_number is not null
-- 回付案は元の議案と同じ国会・同じ番号で別の行になる。元の議案の行を残し、残りは経過の ID の順で決める
qualify row_number() over (
    partition by bill_type, submitted_session, bill_number
    order by session desc, contains(status, '回付案'), progress_id
) = 1
