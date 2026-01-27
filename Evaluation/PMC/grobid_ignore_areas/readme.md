## run grobid api ignore areas

python grobid_inference.py \
../../../data/evaluation/pmc_oa/pdf \
../../../data/evaluation/202512_2000_pmc/output/paddle_L_PMC_IGNORED \
--url https://Sanawnaw-grobid-dev-ignore-areas.hf.space \
--output ../../../data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_ignore_areas \
--workers 4

## Convert grobid tei xml files into txt files

python convert_tei_xml.py
-i ./PMC_xml_ignore_areas\
-o ./grobid_txt
