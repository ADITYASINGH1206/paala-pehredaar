PROFILE ?= paala
STAGE   ?= default

.PHONY: install test lint validate build deploy deploy-all health web

install:
	python3 -m pip install -r backend/requirements-dev.txt

test:
	python3 -m pytest -q

lint:
	ruff check backend scripts
	cfn-lint infra/template.yaml
	python3 scripts/check_template.py

validate:
	cd infra && sam validate --lint

build:
	cd infra && sam build

deploy: build
	cd infra && sam deploy --config-env $(STAGE) --profile $(PROFILE)

deploy-all:
	PROFILE=$(PROFILE) bash scripts/deploy.sh

web:
	cd frontend && npm ci && npm run dev

health:
	curl -s "$$(aws cloudformation describe-stacks --profile $(PROFILE) --region ap-southeast-2 \
	  --stack-name paala-pehredaar-dev --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" \
	  --output text)/health"
