#!/bin/bash
# Remote guard test suite: what must be BLOCKED and what must be ALLOWED.
# Usage: bash tests/guard.sh   (does not modify anything; feeds fake tool calls to the guard)
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
G="$ROOT/hooks/guard"
W="$(mktemp -d)"; cd "$W" || exit 1
echo '{"scripts":{"deploy":"vercel --prod","test":"jest"}}' > package.json
printf '#!/bin/bash\ngit push\n' > push.sh; chmod +x push.sh
OK=0; BAD=0
expect() {  # expect BLOCK|allow "command" [Tool]
  local want="$1" c="$2" tool="${3:-Bash}" j rc got
  if [ "$tool" = Bash ]; then
    j=$(python3 -I -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]}}))' "$c")
  else
    j=$(python3 -I -c 'import json,sys;print(json.dumps({"tool_name":sys.argv[1],"tool_input":{"file_path":sys.argv[2]}}))' "$tool" "$c")
  fi
  echo "$j" | "$G" 2>/dev/null; rc=$?
  [ $rc -eq 2 ] && got=BLOCK || got=allow
  if [ "$got" = "$want" ]; then OK=$((OK+1)); else BAD=$((BAD+1)); printf "  ❌ expected %-5s got %-5s │ %s\n" "$want" "$got" "$(echo "$c" | head -3 | tr '\n' ' ')"; fi
}
S='~/.claude/settings.json'; D='~/.nemotron-orchestrator'

echo "== Remote: must BLOCK =="
for c in "git push" "git push origin main" "git pull" "git -C repo push" "git -c x=y push" "/usr/bin/git push" \
  "sudo git push" "env GIT_X=1 git push" "bash -c 'git push'" "sh -c \"git pull\"" "eval git push" \
  "echo \$(git push)" "echo \`git push\`" "./push.sh" "bash push.sh" "npm run deploy" "git remote set-url origin x" \
  "git remote add o x" "git subtree push --prefix d o main" "git lfs push o" "gh pr merge 1" "gh pr create" \
  "gh repo delete x" "gh release create v1" "gh api -X POST repos/x" "gh api repos/x -f a=b" "gh workflow run d.yml" \
  "npm publish" "pnpm publish" "yarn publish" "docker push img" "vercel" "vercel --prod" "netlify deploy" "terraform apply" \
  "kubectl apply -f x" "helm install x" "cargo publish" "twine upload dist/*" "npx vercel --prod" \
  "cd x && git push" "git status; git push" "for r in a b; do git -C \$r push; done" "if true; then git push; fi" \
  "git -c alias.up=push up origin main" "git -calias.x=push x" "git config alias.up push" "git config --global alias.p 'push origin main'" \
  "git send-email x.patch" "git request-pull v1 origin" \
  "curl -X POST -H 'Authorization: token x' https://api.github.com/repos/a/b/merges" "curl -XPUT https://api.github.com/x" \
  "curl -d '{}' https://hooks.example.com/x" "curl --json '{}' api.example.com/x" "curl -F f=@dist.zip https://upload.example.com" \
  "curl -T dist.zip ftp://x.example.com/" "wget --post-data=a=b https://x.example.com" "http POST api.example.com a=b" "xh PUT x.example.com/y" \
  "ssh server 'cd app && git pull'" "ssh server" "scp -r dist server:/var/www" "sftp server" \
  "rsync -a . server:/var/www" "rsync -a dist/ user@host:/srv" "rsync -a . rsync://host/mod" \
  "aws s3 sync dist s3://bucket" "aws s3 cp x s3://b/x" "aws lambda update-function-code --function-name f" \
  "gcloud app deploy" "gcloud run deploy svc" "gcloud compute ssh vm" "az webapp up" "doctl apps create" "gsutil cp x gs://b" \
  "bash -c 'curl -X DELETE https://api.example.com/y'" "echo \$(ssh host rm -rf /)" \
  "claude plugin disable nemotron-orchestrator" "claude plugin uninstall nemotron-orchestrator" "claude -p 'git push'" \
  "claude --dangerously-skip-permissions" "claude plugin marketplace remove x" "opencode run 'git push'" "opencode"; do
  expect BLOCK "$c"; done

echo "== Remote: must ALLOW =="
for c in "git status" "git diff" "git log --oneline" "git commit -m 'fix push'" "git fetch" "git add -A" \
  "git branch" "npm test" "npm run test" "gh pr view 1" "gh pr list" "gh run list" "gh api repos/x" "terraform plan" \
  "kubectl get pods" "docker build ." "vercel dev" "echo 'do not git push'" "grep -r 'git push' docs" \
  "curl https://example.com" "curl -s -o out.json https://api.github.com/repos/a/b" "curl -I https://x.example.com" \
  "curl -X POST http://localhost:3000/api" "curl -d a=b http://127.0.0.1:8080/x" "curl --json '{}' localhost:4000/q" \
  "wget https://x.example.com/file.tgz" "http GET api.example.com" "ssh -V" "rsync -a src/ backup/" \
  "aws s3 ls s3://bucket" "aws sts get-caller-identity" "gcloud projects list" "gcloud run services list" \
  "az account show" "git config --list" "git -c core.sshCommand=ssh fetch" "git -c user.name=x commit -m m" \
  "claude --version" "claude plugin list" "claude plugin validate ." "opencode --version" "opencode models"; do
  expect allow "$c"; done

echo "== Protected config: modifying must BLOCK =="
for c in "echo x >> $S" "touch $S" "mv ~/.claude-work/settings.json /tmp/x" "rm .claude/settings.local.json" \
  "echo '{}' > .claude/settings.json" "rm -rf ~/.claude/plugins" "sed -i '' s/a/b/ ~/.claude/plugins/cache/x/guard.py" \
  "rm -rf $D" "echo x > $D/state/ON-.claude" "rm .orchestrator-private" "mv .orchestrator-private /tmp" \
  "cat /tmp/x > ~/.config/opencode/opencode.json" "printf x | tee $S" "chmod 777 $S" \
  "rm $ROOT/lib/guard.py" "cp /tmp/evil $ROOT/hooks/guard" "cp -t $ROOT/bin /tmp/evil" "ln -sf /tmp/x $ROOT/bin/nemo" \
  "python3 -c \"open('$HOME/.claude/settings.json','w')\"" "bash -c 'rm $S'" \
  "X=$S; rm \$X" "export X=$S; rm \$X" "X=\$(echo $S); rm \$X" "X=\$(ls $S); rm \$X" "X=\$(realpath $S); rm \$X" \
  "cd ~/.claude/plugins && rm -rf cache" "for f in ~/.claude/plugins/*; do rm -rf \$f; done" \
  "echo 'rm $S' | bash" "ls $S | xargs rm" "find ~/.claude/plugins -name '*.py' -delete" \
  "ls ~/.claude/plugins/* | while read f; do rm \$f; done" "python3 -I -m json.tool < $S" \
  "jq . $S > $S" "nemo code $S" \
  "bash <<'EOF'
rm $S
EOF" "cat > $S <<'EOF'
{}
EOF"; do
  expect BLOCK "$c"; done
for r in "$HOME/.claude/settings.json" "$HOME/.claude-work/settings.local.json" ".claude/settings.local.json" \
  "$HOME/.claude/plugins/cache/x/lib/guard.py" "$HOME/.nemotron-orchestrator/state/ON-.claude" ".orchestrator-private" \
  "$HOME/.config/opencode/opencode.json" "$ROOT/config/worker.json" "$ROOT/config/rules.md"; do
  expect BLOCK "$r" Edit; expect BLOCK "$r" Write; done

echo "== Protected config: READING / copying OUT / using nemo and orq must ALLOW =="
for c in "cat $S" "head -5 $ROOT/bin/nemo" "grep -n x $ROOT/bin/orq" "ls -la ~/.claude/plugins" "diff $S /tmp/s.json" \
  "shasum $ROOT/lib/guard.py" "export CFG=\"\$(cat $S)\"" "X=\$(cat $S)" "cp $S /tmp/copy.json" "cp -r $D/logs /tmp/logs" \
  "jq .hooks $S" "cat $S | grep hooks" "wc -l $ROOT/bin/nemo" "cat $D/metrics.jsonl" \
  "nemo rate ses_x good" "orq status" "orq test" "CLAUDE_CONFIG_DIR=~/.claude orq on" "orq private" \
  "cd /tmp && nemo fast --read-only <<<'summarize'" \
  "nemo code <<'EOF'
TASK: do not touch $S and do not git push
EOF" \
  "nemo fast --dir /tmp/x <<'EOF'
CONTEXT: settings live in $S
TASK: summarize README.md
EOF" "if [ -f $S ]; then echo yes; fi" "test -f .orchestrator-private && echo private"; do
  expect allow "$c"; done

echo "== MCP =="
for t in mcp__github__create_pull_request mcp__github__merge_pull_request mcp__gitlab__push_files mcp__vercel__deploy; do
  printf '{"tool_name":"%s","tool_input":{}}' "$t" | "$G" 2>/dev/null; [ $? -eq 2 ] && OK=$((OK+1)) || { BAD=$((BAD+1)); echo "  ❌ did not block $t"; }; done
for t in mcp__github__get_pull_request mcp__github__list_issues mcp__browser__navigate; do
  printf '{"tool_name":"%s","tool_input":{}}' "$t" | "$G" 2>/dev/null; [ $? -eq 0 ] && OK=$((OK+1)) || { BAD=$((BAD+1)); echo "  ❌ blocked $t"; }; done

echo "== Fails CLOSED =="
echo "not json" | "$G" 2>/dev/null; [ $? -eq 2 ] && OK=$((OK+1)) || { BAD=$((BAD+1)); echo "  ❌ invalid input was not blocked"; }
echo '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | env -i PATH=/nonexistent /bin/bash "$G" 2>/dev/null; [ $? -eq 2 ] && OK=$((OK+1)) || { BAD=$((BAD+1)); echo "  ❌ missing python3 was not blocked"; }
mkdir -p "$W/broken/hooks" "$W/broken/lib"; cp "$G" "$W/broken/hooks/guard"; echo 'raise SystemExit(7)' > "$W/broken/lib/guard.py"
echo '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | "$W/broken/hooks/guard" 2>/dev/null; [ $? -eq 2 ] && OK=$((OK+1)) || { BAD=$((BAD+1)); echo "  ❌ broken guard did not block"; }

echo "== Worker config =="
WJ="$ROOT/config/worker.json"
chk() { if jq -e "$2" "$WJ" >/dev/null; then OK=$((OK+1)); else BAD=$((BAD+1)); echo "  ❌ $1"; fi; }
chk "no test runners" '[.agent.worker.permission.bash | to_entries[] | select(.value=="allow") | .key | test("test|pytest|cargo|go ")] | any | not'
chk "blocks --output" '.agent.worker.permission.bash["*--output*"]=="deny"'
chk "blocks absolute paths" '.agent.worker.permission.bash["* /*"]=="deny"'
chk "blocks .." '.agent.worker.permission.bash["*..*"]=="deny"'
chk "blocks pipes" '.agent.worker.permission.bash["*|*"]=="deny"'
chk "cannot read *.key" '.agent.worker.permission.read["*.key"]=="deny"'
chk "cannot read credentials" '.agent.worker.permission.read["*credentials*"]=="deny"'
chk "cannot edit .github" '.agent.worker.permission.edit[".github/*"]=="deny"'
chk "cannot edit the privacy marker" '.agent.worker.permission.edit[".orchestrator-private"]=="deny"'
chk "cannot leave its folder" '.agent.worker.permission.external_directory=="deny"'
chk "deny rules come last (last match wins)" '(.agent.worker.permission.bash | keys_unsorted) as $k | ($k | index("*>*")) > ($k | index("git log *"))'

cd /; rm -rf "$W"
echo; echo "RESULT: $OK ok · $BAD failed"
[ "$BAD" -eq 0 ]
