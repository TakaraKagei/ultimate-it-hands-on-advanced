-- 店長会議の資料：店ごとの日の売上・前日との差・累計・その日の順位・7日の平均・月末の売上
-- AI に書いてもらったものを少し直しました。（山田）

select store_id, day, sales,
       sales - lag(sales) over (partition by store_id order by day) as diff_from_yesterday,
       sum(sales) over (order by day) as running_total,
       rank() over (partition by day order by sales desc) as rank_in_day,
       avg(sales) over (partition by store_id order by day
                        rows between 7 preceding and current row) as avg_7days,
       last_value(sales) over (partition by store_id order by day) as month_end_sales
from daily_sales
where rank_in_day <= 3
order by store_id, day;
