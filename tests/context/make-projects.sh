#!/bin/zsh
# Creates small sample projects: make-projects.sh <target-directory>
# Only writes files and makes local git commits. No network, no installs.
export PATH="/usr/bin:/bin:$PATH"
set -eu

[[ $# -eq 1 ]] || { print -u2 "usage: ${0:t} <target-directory>"; exit 2 }
mkdir -p -- "$1"
ROOT=${1:A}
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null

# mk <path>: write stdin to a file, creating its folder
mk() { mkdir -p -- "${1:h}"; cat > "$1" }

# begin <project> [branch]: enter a new project, as a git repo if a branch is given
begin() {
  [[ ! -e "$ROOT/$1" ]] || { print -u2 "already exists: $ROOT/$1"; exit 1 }
  mkdir "$ROOT/$1"; cd "$ROOT/$1"
  if [[ $# -gt 1 ]]; then
    git init -q -b "$2"
    git config user.name "Derek Petersen"
    git config user.email "tuxracer@gmail.com"
    git config commit.gpgsign false
  fi
}

save() { git add -A; git commit -q -m "$1" }

PNG='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
png() { mkdir -p -- "${1:h}"; print -r -- "$PNG" | base64 -D > "$1" }

# ---------------------------------------------------------------- 1. npm + compose
begin storefront main
mk package.json <<'E'
{
  "name": "storefront",
  "version": "2.4.1",
  "private": true,
  "scripts": {
    "dev": "vite --port 3000",
    "build": "vite build",
    "test": "vitest run",
    "lint": "eslint src",
    "typecheck": "tsc --noEmit",
    "seed:catalog": "node scripts/seed-catalog.mjs",
    "email:preview": "email dev --dir src/emails"
  },
  "dependencies": { "moment": "^2.30.1", "pg": "^8.13.0", "react": "^19.0.0" },
  "devDependencies": { "eslint": "^9.15.0", "typescript": "^5.7.0", "vite": "^6.0.0", "vitest": "^2.1.0" }
}
E
mk package-lock.json <<'E'
{
  "name": "storefront",
  "version": "2.4.1",
  "lockfileVersion": 3,
  "requires": true,
  "packages": { "": { "name": "storefront", "version": "2.4.1" } }
}
E
mk compose.yaml <<'E'
services:
  postgres:
    image: postgres:17
    environment:
      POSTGRES_PASSWORD: storefront
    ports: ["5432:5432"]
  mailpit:
    image: axllent/mailpit
    ports: ["8025:8025"]
E
mk .gitignore <<< $'node_modules\ndist'
mk README.md <<< $'# Storefront\n\nThe shop front end.'
mk scripts/seed-catalog.mjs <<< '// Inserts sample products into the catalog tables'
mk src/cart.ts <<< $'export const total = (prices: number[]) => prices.reduce((a, b) => a + b, 0)\n// TODO: apply discounts'
mk src/components/Button.tsx <<< $'// TODO: loading state\nexport const Button = () => <button>Buy</button>'
mk src/emails/OrderShipped.tsx <<< 'export const OrderShipped = () => <p>Your order shipped</p>'
save "Start storefront"
mk src/shipping.ts <<< 'export const FREE_SHIPPING_OVER = 50'
save "Add free shipping threshold"
git checkout -q -b checkout-redesign
mk src/components/Checkout.tsx <<< 'export const Checkout = () => <form>One page checkout</form>'
save "One page checkout"
print 'export const isEmpty = (prices: number[]) => prices.length === 0' >> src/cart.ts
save "Detect an empty cart"
print '// round to cents before display' >> src/cart.ts

# ---------------------------------------------------------------- 2. pnpm monorepo
begin trailmap main
mk package.json <<'E'
{
  "name": "trailmap",
  "private": true,
  "scripts": {
    "dev": "pnpm -r --parallel dev",
    "build": "pnpm -r build",
    "lint": "eslint .",
    "tiles:generate": "node tools/generate-tiles.mjs"
  },
  "devDependencies": { "eslint": "^9.15.0", "typescript": "^5.7.0" }
}
E
mk pnpm-workspace.yaml <<< $'packages:\n  - "apps/*"\n  - "packages/*"'
mk pnpm-lock.yaml <<< $'lockfileVersion: \'9.0\'\n\nimporters:\n  .: {}\n  apps/api: {}\n  apps/web: {}\n  packages/ui: {}'
mk .gitignore <<< $'node_modules\ndist'
mk tools/generate-tiles.mjs <<< '// Cuts the elevation data into map tiles'
mk apps/web/package.json <<'E'
{
  "name": "@trailmap/web",
  "private": true,
  "scripts": { "dev": "next dev", "build": "next build", "test": "vitest run" },
  "dependencies": { "@trailmap/ui": "workspace:*", "lodash": "^4.17.21", "next": "^15.0.0" }
}
E
mk apps/web/docs/links.md <<< $'See http://example.com/trails\nand http://example.org/maps'
mk apps/web/docs/guides/printing.md <<< 'Printing help: http://example.com/print'
mk apps/web/app/page.tsx <<< 'export default () => <main>Trails</main>'
mk apps/api/package.json <<'E'
{
  "name": "@trailmap/api",
  "private": true,
  "scripts": {
    "dev": "tsx watch src/server.ts",
    "build": "tsc",
    "test": "vitest run",
    "db:migrate": "drizzle-kit migrate"
  },
  "dependencies": { "drizzle-orm": "^0.36.0", "fastify": "^5.1.0" }
}
E
mk apps/api/src/server.ts <<< $'import Fastify from "fastify"\nconst app = Fastify()\napp.listen({ port: 4000 })'
mk packages/ui/package.json <<'E'
{
  "name": "@trailmap/ui",
  "version": "0.3.0",
  "scripts": { "build": "tsup src/index.ts", "test": "vitest run", "storybook": "storybook dev -p 6006" },
  "devDependencies": { "storybook": "^8.4.0" }
}
E
mk packages/ui/src/index.ts <<< 'export const colors = { trail: "#2f6f3e" }'
save "Set up workspace"
print 'export const radius = 8' >> packages/ui/src/index.ts
save "Add corner radius"
git checkout -q -b offline-maps
mk apps/web/app/offline/page.tsx <<< 'export default () => <main>Saved maps</main>'
save "Add saved maps page"
print 'app.get("/tiles", () => [])' >> apps/api/src/server.ts
save "Stub tiles endpoint"

# ---------------------------------------------------------------- 3. yarn, packageManager field only
begin newsletter-admin main
mk package.json <<'E'
{
  "name": "newsletter-admin",
  "version": "1.0.0",
  "private": true,
  "packageManager": "yarn@4.5.3",
  "scripts": {
    "start": "vite",
    "build": "vite build",
    "test": "jest",
    "lint": "eslint src",
    "digest:send-test": "node scripts/send-test-digest.js",
    "i18n:extract": "formatjs extract 'src/**/*.tsx' --out-file lang/en.json"
  },
  "dependencies": { "axios": "^1.7.0", "react": "^18.3.0" },
  "devDependencies": { "eslint": "^9.15.0", "jest": "^29.7.0" }
}
E
mk .gitignore <<< $'node_modules\ndist\n.yarn/cache'
mk scripts/send-test-digest.js <<< '// Sends the weekly digest to the signed in admin only'
mk lang/en.json <<< '{}'
mk src/App.tsx <<< 'export const App = () => <h1>Newsletter admin</h1>'
mk src/subscribers.ts <<< $'export type Subscriber = { email: string }\nexport const countSubscribers = (all: Subscriber[]) => all.length'
mk src/campaigns/list.ts <<< 'export const campaigns: string[] = []'
save "Initial admin screens"
print '// tell each subscriber which campaign they came from' >> src/campaigns/list.ts
mk src/service-worker.ts <<< 'self.addEventListener("install", () => {})'

# ---------------------------------------------------------------- 4. bun
begin quizbot main
mk package.json <<'E'
{
  "name": "quizbot",
  "module": "src/index.ts",
  "type": "module",
  "scripts": {
    "dev": "bun --watch src/index.ts",
    "questions:import": "bun run scripts/import-questions.ts data/questions.json",
    "leaderboard:reset": "bun run scripts/reset-leaderboard.ts"
  },
  "dependencies": { "chalk": "^5.3.0", "discord.js": "^14.16.0" }
}
E
mk bun.lock <<'E'
{
  "lockfileVersion": 1,
  "workspaces": { "": { "name": "quizbot", "dependencies": { "chalk": "^5.3.0", "discord.js": "^14.16.0" } } },
  "packages": {}
}
E
mk .gitignore <<< 'node_modules'
mk data/questions.json <<'E'
[
  { "q": "Largest planet?", "a": "Jupiter" },
  { "q": "Capital of Peru?", "a": "Lima" },
  { "q": "How many strings on a violin?", "a": "4" }
]
E
mk scripts/import-questions.ts <<< '// Loads a question file into the bot database'
mk scripts/reset-leaderboard.ts <<< '// Sets every score back to zero'
mk src/index.ts <<< 'console.log("quizbot ready")'
mk src/score.test.ts <<< $'import { expect, test } from "bun:test"\ntest("score", () => { expect(1 + 1).toBe(2) })'
for n in jupiter lima violin; do mk "assets/$n.jpeg" <<< "placeholder image $n"; done
save "Quizbot"

# ---------------------------------------------------------------- 5. uv + Makefile
begin weather-etl main
mk pyproject.toml <<'E'
[project]
name = "weather-etl"
version = "0.6.0"
requires-python = ">=3.12"
dependencies = ["duckdb>=1.1", "requests>=2.32"]

[project.scripts]
weather-etl = "weather_etl.cli:main"

[dependency-groups]
dev = ["pytest>=8.3", "ruff>=0.8"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
E
mk uv.lock <<< $'version = 1\nrequires-python = ">=3.12"\n\n[[package]]\nname = "weather-etl"\nversion = "0.6.0"\nsource = { editable = "." }'
mk .python-version <<< '3.12'
mk Makefile <<'E'
.PHONY: backfill publish-report

# Reload every reading since 2020
backfill:
	uv run weather-etl load --since 2020-01-01

# Build the monthly report and upload it
publish-report:
	uv run weather-etl report --upload
E
mk .gitignore <<< $'.venv\n__pycache__'
mk src/weather_etl/__init__.py <<< ''
mk src/weather_etl/cli.py <<< $'def main() -> None:\n    print("weather-etl")'
mk tests/test_humidity.py <<< $'def test_humidity_is_a_percentage():\n    assert 0 <= 55 <= 100'
mk tests/test_wind.py <<< $'def test_wind_is_positive():\n    assert 12 > 0'
mk data/readings.csv <<'E'
date,station,rainfall_mm,humidity
2026-11-01,Harbor,2.5,71
2026-11-01,Summit,0.0,48
2026-11-02,Harbor,11.2,90
2026-11-02,Airport,4.1,77
2026-11-03,Harbor,0.3,66
2026-11-03,Summit,1.9,52
E
save "Weather pipeline"
mkdir -p src/weather_etl/__pycache__ tests/__pycache__
: > src/weather_etl/__pycache__/cli.cpython-312.pyc
: > tests/__pycache__/test_wind.cpython-312.pyc

# ---------------------------------------------------------------- 6. poetry
begin invoice-parser main
mk pyproject.toml <<'E'
[tool.poetry]
name = "invoice-parser"
version = "0.9.2"
description = "Pull totals and line items out of PDF invoices"
authors = ["Accounts Team <accounts@example.com>"]
packages = [{ include = "invoice_parser" }]

[tool.poetry.dependencies]
python = "^3.11"
pypdf = "^5.1"
tabulate = "^0.9"

[tool.poetry.group.dev.dependencies]
black = "^24.10"
pytest = "^8.3"

[tool.poetry.scripts]
invoice-parser = "invoice_parser.cli:main"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
E
mk poetry.lock <<< $'# This file is automatically @generated by Poetry 1.8.4 and should not be changed by hand.\npackage = []\n\n[metadata]\nlock-version = "2.0"\npython-versions = "^3.11"'
mk README.md <<< $'# invoice-parser\n\nUsage: `invoice-parser FILE.pdf`'
mk invoice_parser/__init__.py <<< ''
mk invoice_parser/cli.py <<< $'import sys\n\ndef main() -> None:\n    print("parsing", sys.argv[1])'
mk tests/test_totals.py <<< $'def test_total():\n    assert 10 + 5 == 15'
mk samples/acme.pdf <<< '%PDF-1.4 placeholder'
png samples/scan.png
save "Parse invoices"

# ---------------------------------------------------------------- 7. requirements.txt
begin photo-dedupe main
mk requirements.txt <<< $'Pillow==11.0.0\nimagehash==4.3.1'
mk requirements-dev.txt <<< $'-r requirements.txt\npytest==8.3.4'
mk .gitignore <<< $'.venv\n__pycache__'
mk README.md <<< $'# photo-dedupe\n\n    python3 dedupe.py FOLDER [--dry-run]'
mk dedupe.py <<'E'
"""Find near duplicate photos in a folder."""
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("folder")
parser.add_argument("--dry-run", action="store_true", help="only list duplicates")

if __name__ == "__main__":
    print(parser.parse_args())
E
mk tests/test_dedupe.py <<< $'def test_placeholder():\n    assert True'
mk fixtures/beach.jpg <<< 'beach pixels'
mk fixtures/beach-copy.jpg <<< 'beach pixels'
mk fixtures/forest.jpg <<< 'forest pixels'
save "Photo dedupe script"

# ---------------------------------------------------------------- 8. Rust, main branch is trunk
begin logsift trunk
mk Cargo.toml <<'E'
[package]
name = "logsift"
version = "0.2.0"
edition = "2021"

[dependencies]
E
mk Cargo.lock <<< $'version = 3\n\n[[package]]\nname = "logsift"\nversion = "0.2.0"'
mk .gitignore <<< '/target'
mk src/main.rs <<< $'mod parser;\n\nfn main() {\n    let path = std::env::args().nth(1).expect("usage: logsift FILE");\n    println!("{}", parser::count(&path));\n}'
mk src/parser/mod.rs <<< $'pub fn count(path: &str) -> usize {\n    std::fs::read_to_string(path).map(|s| s.lines().count()).unwrap_or(0)\n}'
mk samples/nginx.log <<'E'
10.0.0.4 - - [01/Dec/2026:10:00:01 +0000] "GET / HTTP/1.1" 200 512
10.0.0.9 - - [01/Dec/2026:10:00:02 +0000] "GET /service/health HTTP/1.1" 200 12
10.0.0.4 - - [01/Dec/2026:10:00:05 +0000] "POST /login HTTP/1.1" 500 88
10.0.0.7 - - [01/Dec/2026:10:00:09 +0000] "GET /about HTTP/1.1" 404 41
10.0.0.4 - - [01/Dec/2026:10:00:12 +0000] "GET /service/status HTTP/1.1" 500 90
E
save "Count log lines"
git branch old-build-script
git checkout -q -b tail-follow-mode
print '// TODO: keep reading when the file grows' >> src/main.rs
save "Note follow mode"
mk src/follow.rs <<< 'pub const POLL_MS: u64 = 250;'
save "Add poll interval"
print '// follow mode will reuse this' >> src/parser/mod.rs
save "Plan parser reuse"

# ---------------------------------------------------------------- 9. Go + compose
begin shortlink main
mk go.mod <<< $'module example.com/shortlink\n\ngo 1.23'
mk cmd/shortlink/main.go <<< $'package main\n\nimport "net/http"\n\nfunc main() {\n\t_ = http.ListenAndServe(":8080", nil)\n}'
mk cmd/migrate/main.go <<< $'package main\n\nimport "fmt"\n\n// Applies the SQL files in migrations/ to the database.\nfunc main() {\n\tfmt.Println("migrating")\n}'
mk internal/slug/slug.go <<< $'package slug\n\n// Valid reports whether s can be used as a short link.\nfunc Valid(s string) bool { return len(s) > 2 }'
mk internal/slug/slug_test.go <<< $'package slug\n\nimport "testing"\n\nfunc TestValid(t *testing.T) {\n\tif !Valid("abc") {\n\t\tt.Fatal("want valid")\n\t}\n}'
mk migrations/001_links.sql <<< 'CREATE TABLE links (slug text PRIMARY KEY, url text NOT NULL);'
mk docker-compose.yml <<'E'
services:
  linkdb:
    image: postgres:16
    environment:
      POSTGRES_PASSWORD: shortlink
    ports: ["5432:5432"]
  cache:
    image: valkey/valkey:8
    ports: ["6379:6379"]
E
mk .gitignore <<< '/bin'
save "Short link service"

# ---------------------------------------------------------------- 10. Swift package
begin pocket-budget main
mk Package.swift <<'E'
// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "PocketBudget",
    platforms: [.macOS(.v13)],
    products: [
        .executable(name: "budget", targets: ["budget"]),
        .library(name: "BudgetKit", targets: ["BudgetKit"]),
    ],
    dependencies: [
        .package(url: "https://github.com/apple/swift-argument-parser", from: "1.5.0"),
    ],
    targets: [
        .target(name: "BudgetKit"),
        .executableTarget(name: "budget", dependencies: [
            "BudgetKit",
            .product(name: "ArgumentParser", package: "swift-argument-parser"),
        ]),
        .testTarget(name: "BudgetKitTests", dependencies: ["BudgetKit"]),
    ]
)
E
mk .gitignore <<< '.build'
mk README.md <<< $'# PocketBudget\n\nCommands: `summary`, `add`, `export`'
mk Sources/BudgetKit/Currency.swift <<< $'public func cents(_ amount: Double) -> Int { Int((amount * 100).rounded()) }'
mk Sources/budget/Budget.swift <<'E'
import ArgumentParser
import BudgetKit

@main
struct Budget: ParsableCommand {
    static let configuration = CommandConfiguration(subcommands: [Summary.self])
}

struct Summary: ParsableCommand {
    func run() { print("Spent so far:", cents(12.5)) }
}
E
mk Tests/BudgetKitTests/CurrencyTests.swift <<< $'import XCTest\n@testable import BudgetKit\n\nfinal class CurrencyTests: XCTestCase {\n    func testCents() { XCTAssertEqual(cents(1.5), 150) }\n}'
png Artwork/icon.png
save "Budget command line tool"

# ---------------------------------------------------------------- 11. Makefile
begin sensor-firmware main
mk Makefile <<'E'
CC = arm-none-eabi-gcc
PORT ?= /dev/cu.usbmodem101
SRC = $(wildcard src/*.c)

.PHONY: all flash monitor memory-report check clean

all: build/firmware.elf

build/firmware.elf: $(SRC)
	mkdir -p build
	$(CC) -Iinclude -o $@ $(SRC)

# Write the firmware to the board
flash: all
	openocd -c "program build/firmware.elf verify reset exit" -c "serial $(PORT)"

# Serial console
monitor:
	screen $(PORT) 115200

# Flash and RAM use per section
memory-report: all
	arm-none-eabi-size -A build/firmware.elf

# Unit tests on this machine
check:
	cc -Iinclude -o /tmp/sensor-check tests/test_filter.c src/filter.c && /tmp/sensor-check

clean:
	rm -rf build
E
mk .gitignore <<< '*.o'
mk include/filter.h <<< 'int smooth(int previous, int current);'
mk src/filter.c <<< $'#include "filter.h"\n\nint smooth(int previous, int current) { return (previous * 3 + current) / 4; }'
mk src/main.c <<< $'#include "filter.h"\n\nint main(void) { return smooth(0, 0); }'
mk tests/test_filter.c <<< $'#include "filter.h"\n\nint main(void) { return smooth(4, 4) == 4 ? 0 : 1; }'
save "Sensor firmware"

# ---------------------------------------------------------------- 12. justfile
begin homelab main
mk justfile <<'E'
# Show the recipes
default:
    @just --list

# Push configuration to one host (nas, pi, router)
deploy host:
    ansible-playbook -i hosts.ini site.yml --limit {{host}}

# Back up every host to the nas
backup:
    ansible-playbook -i hosts.ini backup.yml

# Put back the backup from a date (YYYY-MM-DD)
restore date:
    ansible-playbook -i hosts.ini restore.yml -e backup_date={{date}}

# Renew the TLS certificates
renew-certs:
    ansible-playbook -i hosts.ini certs.yml

# Check the playbooks for mistakes
lint:
    ansible-lint site.yml
E
mk hosts.ini <<< $'[servers]\nnas ansible_host=192.168.1.20\npi ansible_host=192.168.1.31\n\n[network]\nrouter ansible_host=192.168.1.1'
mk hosts.staging.ini <<< $'[servers]\nnas ansible_host=192.168.50.20\n\n[network]\nrouter ansible_host=192.168.50.1'
for p in site backup restore certs; do mk "$p.yml" <<< $'- hosts: all\n  roles:\n    - media'; done
mk roles/media/tasks/main.yml <<< $'- name: Make the media folder\n  file:\n    path: /srv/media\n    state: directory'
save "Home lab playbooks"

# ---------------------------------------------------------------- 13. docker compose
begin clinic-stack main
mk docker-compose.yml <<'E'
services:
  portal:
    build: ./portal
    ports:
      - "8000:8000"
    env_file: .env
    depends_on:
      - records-db
      - queue

  # Sends appointment reminders from the queue
  reminder-worker:
    build: ./portal
    command: python -m portal.reminders
    env_file: .env
    depends_on:
      - queue

  records-db:
    image: postgres:16
    environment:
      POSTGRES_USER: clinic
      POSTGRES_DB: clinic
      POSTGRES_PASSWORD: example
    volumes:
      - records:/var/lib/postgresql/data

  queue:
    image: redis:7

volumes:
  records:
E
mk .env <<< 'CLINIC_NAME=Example Clinic'
mk .env.sample <<< 'CLINIC_NAME='
mk portal/.env.test <<< 'CLINIC_NAME=Test Clinic'
mk portal/Dockerfile <<< $'FROM python:3.12-slim\nCOPY . /app\nWORKDIR /app\nCMD ["python", "-m", "portal"]'
mk portal/portal/__main__.py <<< 'print("portal")'
mk portal/portal/reminders.py <<< 'print("reminders")'
save "Clinic services"

# ---------------------------------------------------------------- 14. Ruby on Rails, main branch is master
begin bookclub master
mk Gemfile <<'E'
source "https://rubygems.org"

gem "rails", "~> 8.0"
gem "sqlite3"

group :development, :test do
  gem "rspec-rails"
  gem "rubocop", require: false
end
E
mk Gemfile.lock <<'E'
GEM
  remote: https://rubygems.org/
  specs:
    rails (8.0.0)
    rspec-rails (7.1.0)
    rubocop (1.69.0)
    sqlite3 (2.3.0)

PLATFORMS
  arm64-darwin

DEPENDENCIES
  rails (~> 8.0)
  rspec-rails
  rubocop
  sqlite3

BUNDLED WITH
   2.5.23
E
mk .ruby-version <<< '3.3.6'
mk Rakefile <<< $'require_relative "config/application"\nRails.application.load_tasks'
mk bin/rails <<< $'#!/usr/bin/env ruby\nAPP_PATH = File.expand_path("../config/application", __dir__)\nrequire_relative "../config/boot"\nrequire "rails/commands"'
chmod +x bin/rails
mk config/boot.rb <<< 'require "bundler/setup"'
mk config/application.rb <<< $'require "rails/all"\nmodule Bookclub\n  class Application < Rails::Application; end\nend'
mk app/models/meeting.rb <<< $'class Meeting < ApplicationRecord\n  validates :starts_at, presence: true\nend'
mk db/migrate/20261001090000_create_meetings.rb <<< $'class CreateMeetings < ActiveRecord::Migration[8.0]\n  def change\n    create_table(:meetings) { |t| t.datetime :starts_at }\n  end\nend'
mk lib/tasks/meetings.rake <<< $'namespace :meetings do\n  desc "Email everyone about the next meeting"\n  task remind: :environment do\n    puts "reminding"\n  end\nend'
mk spec/models/meeting_spec.rb <<< $'RSpec.describe Meeting do\n  it { is_expected.not_to be_nil }\nend'
mk spec/models/member_spec.rb <<< $'RSpec.describe "Member" do\n  it { is_expected.not_to be_nil }\nend'
save "Book club app"
git checkout -q -b reading-lists
mk app/models/reading_list.rb <<< $'class ReadingList < ApplicationRecord\nend'
save "Add reading lists"
print '# meetings will link to a reading list' >> app/models/meeting.rb
git add app/models/meeting.rb

# ---------------------------------------------------------------- 15. no project at all
begin downloads-pile
mk "Flight Itinerary March.txt" <<< 'LIS to SFO'
mk "tax form 2025.txt" <<< 'Form placeholder'
mk report.txt <<< 'Quarterly report'
mk emails.txt <<< $'ana@example.com\nraj@example.com\nana@example.com\nlee@example.com\nraj@example.com'
mk run-backup.sh <<< $'#!/bin/zsh\necho "backing up"'
mk printer-driver.pkg <<< 'placeholder installer package'
mk build-tool.dmg <<< 'placeholder disk image'
mk project-notes/ideas.txt <<< 'Build a bird feeder'
zip -q -r project-notes.zip project-notes
rm -r project-notes

print "Created $(ls -1 "$ROOT" | wc -l | tr -d ' ') projects in $ROOT"
