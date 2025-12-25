with

profiles as (
	SELECT
	multiIf(
		faculty = 'РТФ', 1,
		faculty = 'РКФ', 2,
		faculty = 'ФЭТ', 3,
		faculty = 'ФСУ', 4,
		faculty = 'ФВС', 5,
		faculty = 'ГФ', 6,
		faculty = 'ФБ', 7,
		faculty = 'ЭФ', 8,
		faculty = 'ФИТ', 9,
		faculty = 'ЮФ', 10,
		faculty = 'ПИШ', 11,
		faculty = 'ЗиВФ', 12,
		faculty = 'ФДО', 13,
		14
	) as f_order,
	faculty, code_direction, direction, prolife, form_study, type_fin,
	if(education_level = 'Магистратура', education_level, 'Бакалавриат/Специалитет') as education_level,
	place_count, sum(total_statements) as total_st, sum(failed_statements) as fail_st,
	sumIf(total_statements, `source` = 'ЕПГУ') as original_epgu, sumIf(original_statements, `source` <> 'ЕПГУ') as original_another,
	sumIf(original_statements, `source` <> 'ЕПГУ') + sumIf(total_statements, `source` = 'ЕПГУ') as original_all,
	date_report
	FROM data_lake.acn_by_days

	where date_report = toDateTime('2023-09-10 23:00:00', 'UTC')
	and type_fin ='Бюджет'
	and form_study ='Очная'
	GROUP BY faculty, code_direction, direction, prolife, form_study, type_fin, education_level,
	place_count, date_report
	ORDER BY f_order, code_direction, prolife
),
directions as (
	select f_order,
	faculty, code_direction, direction, /*prolife,*/ form_study, type_fin, education_level,
	sum(place_count) as place_count, sum(total_st) as total_st, sum(fail_st) as fail_st,
	sum(original_all) as original_all,
	sum(original_epgu) as original_epgu,  sum(original_another) as original_another,
	date_report
from profiles
group by f_order, faculty, code_direction, direction, form_study, type_fin, education_level, date_report
order by f_order, code_direction
),
faculties as (
	select f_order,
	faculty, form_study, type_fin, education_level,
	sum(place_count) as place_count, sum(total_st) as total_st, sum(fail_st) as fail_st,
	sum(original_all) as original_all,
	sum(original_epgu) as original_epgu,  sum(original_another) as original_another,
	date_report
from profiles
group by f_order, faculty, form_study, type_fin, education_level, date_report
order by f_order
),
all_total as (
	select 0 as f_order, form_study, type_fin, education_level,
	sum(place_count) as place_count, sum(total_st) as total_st, sum(fail_st) as fail_st,
	sum(original_all) as original_all,
	sum(original_epgu) as original_epgu,  sum(original_another) as original_another,
	date_report
from profiles
group by form_study, type_fin, education_level, date_report
)

select *
FROM all_total

