SELECT

--Tracking Number

b.Tracking_number as "Tracking number",
b.insert_time,
--Service type
b.service_type as "Service type",
--Import office
kou.ENT_COMPANY_CODE as "Import Office",
kou.ENT_BRANCH_CODE as "Branch Office",
kou.ENT_DEPARTMENT_CODE as "Department Office",


CASE
WHEN KOU.ENT_COMPANY_CODE IN ( 'CAKN', 'USKN', 'MXKN') THEN 'North america'
WHEN KOU.ENT_COMPANY_CODE IN ( 'CRKN','PAKN','GTKN') THEN 'Central america'
WHEN KOU.ENT_COMPANY_CODE IN ( 'BRKN', 'CLKN','COKN') THEN 'South america'
end as "Zone",

--Consignee Customer Code

clbuyer.CODE AS "Customer code",
--Consignee Customer Name
address.NAME  AS "Customer name",
--Origin Airport
bs.MA_ORIGIN_LOCATION_CODE as "Origin airport",
--Destination Airport
bs.MA_dest_location_code as "Destination airport",
--Origin Country
bs.MA_ORIGIN_AP_CON_CODE as "Origin country",
--Destination Country
bs.MA_DESTINATION_COUNTRY_CODE as "Destination country",
--dg?
cd.is_dangerous_goods,

cd.chargeable_weight_value as "Weight KG",

 

(Select inD.TOTAL_AMOUNT_VALUE
from salog.document doc
join salog.document_code dccode on dccode.id = doc.document_code_id
join SALOG.BOOKING_DOCUMENTS_X dcx on dcx.document_id = doc.id
join SALOG.SINGLE_INVOICE  sin on sin.document_id = doc.id
join SALOG.INVOICE_DATA inD on inD.id = sin.INVOICE_DATA_id
where dcx.booking_id = b.id
and doc.ENT_COMPANY_CODE = kou.ENT_COMPANY_CODE
and dccode.code = 'I02'
and sin.INVOICE_TO_ID = clbuyer.id
and rownum < 2
) as "Invoice amount",

 

(Select inD.TOTAL_AMOUNT_unit
from salog.document doc
join salog.document_code dccode on dccode.id = doc.document_code_id
join SALOG.BOOKING_DOCUMENTS_X dcx on dcx.document_id = doc.id
join SALOG.SINGLE_INVOICE  sin on sin.document_id = doc.id
join SALOG.INVOICE_DATA inD on inD.id = sin.INVOICE_DATA_id
where dcx.booking_id = b.id
and doc.ENT_COMPANY_CODE = kou.ENT_COMPANY_CODE
and dccode.code = 'I02'
and sin.INVOICE_TO_ID = clbuyer.id
and inD.TOTAL_AMOUNT_unit = 'USD'
and rownum < 2
) as "Invoice Currency"

 
from salog.booking b
join salog.conditions condi on condi.BOOKING_ID = b.id
join SALOG.DEPARTMENT_ASSIGNMENT da on da.booking_id = b.id
join salog.KN_ORGANISATIONAL_UNIT kou on kou.id = da.DEPARTMENT_ID
join salog.involved_office inOffice on inOffice.DEPARTMENT_ASSIGNMENT_ID = da.id
join SALOG.CARGO_DETAIL cd on cd.booking_id = b.id
join salog.booking_summary bs on bs.booking_id = b.id

 
join SALOG.CLIENT_ASSIGNMENT clabuyer on clabuyer.BOOKING_ID = b.id
join salog.client clbuyer on clbuyer.ID = clabuyer.client_id
join salog.address address on address.id = clbuyer.CU_INTERNAT_ADDR_ID

 

where
1=1

 
and
inOffice.role = 'IOF'


AND KOU.ENT_COMPANY_CODE in (
'CAKN', 'USKN', 'MXKN',
'CRKN','PAKN',--'GTKN',
--'BRKN'
'CLKN','COKN'
)

and b.insert_time between '01-JAN-2025' AND '30-JAN-2025'
and b.service_Type=  'HAWB'
and bs.MA_ORIGIN_LOCATION_CODE is not null
and bs.MA_dest_location_code is not null
and bs.MA_ORIGIN_AP_CON_CODE is not null
and bs.MA_DESTINATION_COUNTRY_CODE is not null
and clabuyer.role = 'CN'
and bs.MA_DESTINATION_COUNTRY_CODE in ('CA','US','MX','CR','PA','GT','BR','CL','CO')
and kou.ent_department_code = 'AI'
AND SUBSTR(kou.ENT_COMPANY_CODE, 1,2 ) = bs.MA_DESTINATION_COUNTRY_CODE

 

--Invoice value
and (Select inD.TOTAL_AMOUNT_VALUE
from salog.document doc
join salog.document_code dccode on dccode.id = doc.document_code_id
join SALOG.BOOKING_DOCUMENTS_X dcx on dcx.document_id = doc.id
join SALOG.SINGLE_INVOICE  sin on sin.document_id = doc.id
join SALOG.INVOICE_DATA inD on inD.id = sin.INVOICE_DATA_id
where dcx.booking_id = b.id
and doc.ENT_COMPANY_CODE = kou.ENT_COMPANY_CODE
and dccode.code = 'I02'
and sin.INVOICE_TO_ID = clbuyer.id
and rownum < 2
) is not null

--Invoice currency

AND
(Select inD.TOTAL_AMOUNT_unit
from salog.document doc
join salog.document_code dccode on dccode.id = doc.document_code_id
join SALOG.BOOKING_DOCUMENTS_X dcx on dcx.document_id = doc.id
join SALOG.SINGLE_INVOICE  sin on sin.document_id = doc.id
join SALOG.INVOICE_DATA inD on inD.id = sin.INVOICE_DATA_id
where dcx.booking_id = b.id
and doc.ENT_COMPANY_CODE = kou.ENT_COMPANY_CODE
and dccode.code = 'I02'
and sin.INVOICE_TO_ID = clbuyer.id
and inD.TOTAL_AMOUNT_unit = 'USD'
and rownum < 2
) IS NOT NULL