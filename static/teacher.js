let currentExamList = [];
        let currentExamQuestions = [];
        let currentBankQuestions = [];
        let globalClassCache = []; 
        let currentSelectedClassId = null; 
        let currentOptionLetters = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'];

        function switchTab(tabId) {
            document.querySelectorAll('.menu-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            
            document.getElementById('btn-' + tabId).classList.add('active');
            document.getElementById(tabId).classList.add('active');

            if (tabId === 'tab-exam') {
                loadClassesCache().then(() => loadExams());
            } else if (tabId === 'tab-students') {
                loadClasses();
            } else if (tabId === 'tab-questions') {
                loadExamSelects();
                loadQuestionBank();
            }
        }

        async function loadClassesCache() {
            try {
                const res = await fetch('/api/teacher/classes');
                globalClassCache = await res.json();
            } catch(e) { console.error(e); }
        }

        async function loadExams() {
            try {
                const res = await fetch('/api/teacher/exams');
                const data = await res.json();
                currentExamList = data;
                
                const tbody = document.getElementById('examTableBody');
                tbody.innerHTML = '';
                
                data.forEach(e => {
                    let statusLabel = '';
                    let actionBtn = '';
                    
                    let allowedArray = e.allowed_classes ? e.allowed_classes.split(',') : [];
                    let checkedNames = [];
                    globalClassCache.forEach(c => {
                        if (allowedArray.includes(String(c.id))) {
                            checkedNames.push(c.class_name);
                        }
                    });

                    let statsHint = '';
                    if (e.is_active === 1 && e.remaining_seconds !== null && e.remaining_seconds !== undefined) {
                        const totalMinutes = Math.floor(e.remaining_seconds / 60);
                        const remainSeconds = e.remaining_seconds % 60;
                        statsHint = `剩余 ${totalMinutes} 分 ${String(remainSeconds).padStart(2, '0')} 秒 · 已提交 ${e.submitted_student_count} 人 · 已锁卷 ${e.locked_student_count} 人`;
                    } else {
                        statsHint = `允许班级 ${e.allowed_class_count} 个 · 已提交 ${e.submitted_student_count} 人 · 已锁卷 ${e.locked_student_count} 人`;
                    }

                    let checkboxGroupHtml = '';
                    if (e.is_active === 0 || e.is_active === 2) {
                        let summaryText = checkedNames.length > 0 ? checkedNames.join(', ') : '未选择班级 (点击展开配置)';
                        checkboxGroupHtml = `
                            <details style="cursor: pointer; outline: none; padding: 0.2rem 0;">
                                <summary style="font-size: 0.85rem; color: var(--primary); font-weight: 600;">
                                    ${summaryText}
                                </summary>
                                <div class="class-checkbox-group" id="class-group-${e.id}" style="margin-top: 0.5rem;">
                        `;
                        globalClassCache.forEach(c => {
                            let isChecked = allowedArray.includes(String(c.id)) ? 'checked' : '';
                            checkboxGroupHtml += `
                                <label class="class-checkbox-item">
                                    <input type="checkbox" value="${c.id}" ${isChecked} onchange="syncDetailsSummary(${e.id})">
                                    <span>${c.class_name}</span>
                                </label>
                            `;
                        });
                        checkboxGroupHtml += `</div></details>`;
                    } else {
                        checkboxGroupHtml = checkedNames.length > 0 
                            ? checkedNames.map(n => `<span class="badge badge-gray" style="margin-right:0.25rem; display:inline-block;">${n}</span>`).join('')
                            : '<span style="color:#94a3b8; font-size:0.85rem;">未绑定考场范围</span>';
                    }

                    if (e.is_active === 0) {
                        statusLabel = '<span class="badge badge-gray">未激活</span>';
                        actionBtn = `<button class="btn btn-sm btn-success" onclick="controlExam(${e.id}, 'activate')">确认班级并激活</button>`;
                    } else if (e.is_active === 1) {
                        statusLabel = '<span class="badge badge-green">进行中</span>';
                        actionBtn = `<button class="btn btn-sm" style="background:var(--danger);" onclick="controlExam(${e.id}, 'end')">手动结束封卷</button>`;
                    } else if (e.is_active === 2) {
                        statusLabel = '<span class="badge badge-red">已结束</span>';
                        actionBtn = `<button class="btn btn-sm btn-success" onclick="controlExam(${e.id}, 'activate')">覆盖再次激活</button>`;
                    }
                    
                    tbody.innerHTML += `
                        <tr>
                            <td>${e.id}</td>
                            <td>
                                <strong>${e.exam_name}</strong>
                                <div style="margin-top:0.3rem; font-size:0.78rem; color:#64748b;">${statsHint}</div>
                            </td>
                            <td>${e.duration}</td>
                            <td>${checkboxGroupHtml}</td>
                            <td>${statusLabel}</td>
                            <td>${actionBtn}</td>
                        </tr>
                    `;
                });
            } catch (err) { console.error(err); }
        }

        function syncDetailsSummary(examId) {
            const container = document.getElementById(`class-group-${examId}`);
            const boxes = container.querySelectorAll('input[type="checkbox"]:checked');
            let names = [];
            boxes.forEach(cb => names.push(cb.nextElementSibling.innerText));
            const summary = container.parentElement.querySelector('summary');
            if (summary) {
                summary.innerText = names.length > 0 ? names.join(', ') : '未选择班级 (点击展开配置)';
            }
        }

        async function createExam() {
            const name = document.getElementById('newExamName').value;
            const duration = document.getElementById('newExamDuration').value;
            if(!name.trim() || !duration) { alert("请完整填写考试名称和时长！"); return; }
            
            const fd = new URLSearchParams(); 
            fd.append('exam_name', name);
            fd.append('duration', duration);
            
            const res = await fetch('/api/teacher/create_exam', { method: 'POST', body: fd });
            const data = await res.json();
            alert(data.message);
            document.getElementById('newExamName').value = '';
            loadExams();
        }

        async function controlExam(examId, action) {
            const fd = new URLSearchParams();
            fd.append('exam_id', examId);

            if (action === 'activate') {
                const exam = currentExamList.find(item => item.id === examId);
                if (exam && exam.has_unexported_answers) {
                    const shouldContinue = confirm("这场考试上一次答题留存还没有导出。若现在重新开始，旧答题详情会被清空。确定继续吗？");
                    if (!shouldContinue) return;
                }
                const groupContainer = document.getElementById(`class-group-${examId}`);
                const checkedBoxes = groupContainer.querySelectorAll('input[type="checkbox"]:checked');
                let classIdsArr = [];
                checkedBoxes.forEach(cb => classIdsArr.push(cb.value));
                
                if (classIdsArr.length === 0) {
                    alert("发布前，请先在折叠栏中勾选允许参加本场考试的班级！");
                    return;
                }
                fd.append('allowed_classes', classIdsArr.join(','));
                
                const res = await fetch('/api/teacher/activate_exam', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message);
            } else {
                if (!confirm("确定要立刻强行终止这场考试吗？提示：全体学生端将立刻切断作答。")) return;
                const res = await fetch('/api/teacher/end_exam', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message);
            }
            loadExams();
        }


        async function loadClasses() {
            try {
                const res = await fetch('/api/teacher/classes');
                const data = await res.json();
                const container = document.getElementById('classListContainer');
                container.innerHTML = '';
                
                if(data.length === 0) {
                    container.innerHTML = '<span style="color:#94a3b8; font-size:0.85rem;">暂无班级数据</span>';
                    return;
                }
                data.forEach(c => {
                    container.innerHTML += `<div class="list-item" id="class-item-${c.id}" onclick="selectClass(${c.id}, '${c.class_name}')">${c.class_name}</div>`;
                });
            } catch (err) { console.error(err); }
        }

        async function selectClass(classId, className) {
            currentSelectedClassId = classId; 
            document.querySelectorAll('.split-sidebar .list-item').forEach(i => i.classList.remove('active'));
            const target = document.getElementById(`class-item-${classId}`);
            if(target) target.classList.add('active');
            
            document.getElementById('currentClassTitle').innerText = `当前选中班级：${className}`;
            document.getElementById('btnDeleteClass').style.display = 'inline-block'; 
            
            try {
                const res = await fetch(`/api/teacher/class_students?class_id=${classId}`);
                const students = await res.json();
                const tbody = document.getElementById('studentTableBody');
                tbody.innerHTML = '';
                
                if (students.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="2" style="color: #94a3b8; text-align: center;">该班级尚无绑定学生记录</td></tr>';
                    return;
                }
                students.forEach(s => {
                    tbody.innerHTML += `<tr><td>${s.student_id}</td><td>${s.student_name}</td></tr>`;
                });
            } catch (err) { console.error(err); }
        }

        async function deleteCurrentClass() {
            if(!currentSelectedClassId) return;
            if(!confirm("警告：确定要彻底解散并删除此班级吗？这将会级联清空该班级下的所有学生白名单名册，本操作不可逆！")) return;
            
            const fd = new URLSearchParams();
            fd.append('class_id', currentSelectedClassId);
            
            try {
                const res = await fetch('/api/teacher/delete_class', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message);
                
                currentSelectedClassId = null;
                document.getElementById('currentClassTitle').innerText = '请选择左侧班级查看名单';
                document.getElementById('btnDeleteClass').style.display = 'none';
                document.getElementById('studentTableBody').innerHTML = '<tr><td colspan="2" style="color: #94a3b8; text-align: center;">暂无数据</td></tr>';
                
                loadClasses(); 
            } catch(e) { alert("删除请求发送失败，请核验网络状态"); }
        }

        async function uploadStudents() {
            const className = document.getElementById('className').value;
            const fileInput = document.getElementById('studentExcel');
            if(!className.trim() || !fileInput.files[0]) { alert("班级名称和文件不能为空！"); return; }
            
            const fd = new FormData();
            fd.append('class_name', className);
            fd.append('file', fileInput.files[0]);

            const res = await fetch('/api/teacher/upload_students', { method: 'POST', body: fd });
            const data = await res.json();
            alert(data.message || data.detail);
            document.getElementById('className').value = '';
            fileInput.value = '';
            loadClasses();
        }


        async function loadExamSelects() {
            try {
                const res = await fetch('/api/teacher/exams');
                const exams = await res.json();
                const select = document.getElementById('qExamSelect');
                select.innerHTML = '<option value="">-- 请选择目标考试查看或追加题目 --</option>';
                
                exams.forEach(e => {
                    select.innerHTML += `<option value="${e.id}">${e.exam_name} (ID: ${e.id})</option>`;
                });
                document.getElementById('questionNavGrid').innerHTML = '';
                clearQuestionForm();
                await loadExamQuestionPool();
            } catch (err) { console.error(err); }
        }

        async function loadExamQuestions() {
            const examId = document.getElementById('qExamSelect').value;
            const grid = document.getElementById('questionNavGrid');
            grid.innerHTML = '';
            clearQuestionForm();
            if(!examId) return;
            
            try {
                const res = await fetch(`/api/teacher/exam_questions?exam_id=${examId}`);
                const questions = await res.json();
                currentExamQuestions = questions;
                
                questions.forEach((q, index) => {
                    grid.innerHTML += `<div class="q-grid-item" id="q-nav-${q.id}" onclick="selectQuestion(${q.id}, ${index})">${index + 1}</div>`;
                });
                grid.innerHTML += `<div class="q-grid-item add-btn" onclick="clearQuestionForm()">+</div>`;
            } catch (err) { console.error(err); }
        }

        async function loadExamWorkspace() {
            await loadExamQuestions();
            await loadExamQuestionPool();
        }

        async function loadQuestionBank() {
            const type = document.getElementById('bankTypeFilter').value;
            const tbody = document.getElementById('bankTableBody');
            tbody.innerHTML = '<tr><td colspan="5" style="color:#94a3b8; text-align:center;">加载中...</td></tr>';
            try {
                const query = type ? `?question_type=${type}` : '';
                const res = await fetch(`/api/teacher/question_bank${query}`);
                const items = await res.json();
                currentBankQuestions = items;
                if (!items.length) {
                    tbody.innerHTML = '<tr><td colspan="5" style="color:#94a3b8; text-align:center;">暂无题库数据</td></tr>';
                    return;
                }
                tbody.innerHTML = '';
                items.forEach(item => {
                    const summary = (item.content || '').replace(/\s+/g, ' ').slice(0, 36) || '空题干';
                    tbody.innerHTML += `
                        <tr>
                            <td>${item.id}</td>
                            <td>${formatQuestionType(item.question_type)}</td>
                            <td title="${escapeHtml(item.content || '')}">${escapeHtml(summary)}</td>
                            <td>${item.max_score}</td>
                            <td>
                                <button class="btn btn-sm" type="button" onclick="fillBankQuestionToForm(${item.id})">回填表单</button>
                                <button class="btn btn-sm btn-success" type="button" style="margin-left:0.35rem;" onclick="addBankQuestionToPool(${item.id})">加入候选池</button>
                            </td>
                        </tr>
                    `;
                });
            } catch (err) {
                tbody.innerHTML = '<tr><td colspan="5" style="color:#dc2626; text-align:center;">题库加载失败</td></tr>';
            }
        }

        async function loadExamQuestionPool() {
            const examId = document.getElementById('qExamSelect').value;
            const tbody = document.getElementById('poolTableBody');
            if (!examId) {
                tbody.innerHTML = '<tr><td colspan="4" style="color:#94a3b8; text-align:center;">先选择考试</td></tr>';
                return;
            }
            tbody.innerHTML = '<tr><td colspan="4" style="color:#94a3b8; text-align:center;">加载中...</td></tr>';
            try {
                const res = await fetch(`/api/teacher/exam_question_pool?exam_id=${examId}`);
                const items = await res.json();
                if (!items.length) {
                    tbody.innerHTML = '<tr><td colspan="4" style="color:#94a3b8; text-align:center;">当前考试候选池为空</td></tr>';
                    return;
                }
                tbody.innerHTML = '';
                items.forEach(item => {
                    const summary = (item.content || '').replace(/\s+/g, ' ').slice(0, 28) || '空题干';
                    tbody.innerHTML += `
                        <tr>
                            <td>${item.id}</td>
                            <td>${formatQuestionType(item.question_type)}</td>
                            <td title="${escapeHtml(item.content || '')}">${escapeHtml(summary)}</td>
                            <td><button class="btn btn-sm" type="button" style="background:#dc2626;" onclick="removePoolQuestion(${item.id})">移除</button></td>
                        </tr>
                    `;
                });
            } catch (err) {
                tbody.innerHTML = '<tr><td colspan="4" style="color:#dc2626; text-align:center;">候选池加载失败</td></tr>';
            }
        }

        function formatQuestionType(type) {
            const mapping = { single: '单选', multiple: '多选', blank: '填空', code: '程序题' };
            return mapping[type] || type;
        }

        function escapeHtml(value) {
            return String(value || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#39;');
        }

        function addManualTestCase(inputValue = '', outputValue = '') {
            const container = document.getElementById('manualTestCasesContainer');
            const index = container.querySelectorAll('.manual-case-item').length + 1;
            const block = document.createElement('div');
            block.className = 'manual-case-item';
            block.style.border = '1px solid var(--border)';
            block.style.borderRadius = '0.5rem';
            block.style.padding = '0.75rem';
            block.style.background = '#f8fafc';
            block.innerHTML = `
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                    <strong style="color:#334155;">测试点 ${index}</strong>
                    <button class="btn btn-sm" type="button" style="background:#dc2626;" onclick="this.closest('.manual-case-item').remove(); refreshManualTestCaseLabels();">删除</button>
                </div>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.75rem;">
                    <div>
                        <label style="display:block; font-size:0.85rem; margin-bottom:0.35rem; color:#475569;">输入 .in</label>
                        <textarea class="manual-case-input" rows="4" style="width:100%;" placeholder="输入测试点标准输入">${inputValue}</textarea>
                    </div>
                    <div>
                        <label style="display:block; font-size:0.85rem; margin-bottom:0.35rem; color:#475569;">输出 .out</label>
                        <textarea class="manual-case-output" rows="4" style="width:100%;" placeholder="输入测试点标准输出">${outputValue}</textarea>
                    </div>
                </div>
            `;
            container.appendChild(block);
            refreshManualTestCaseLabels();
        }

        function refreshManualTestCaseLabels() {
            document.querySelectorAll('.manual-case-item').forEach((item, index) => {
                const title = item.querySelector('strong');
                if (title) title.innerText = `测试点 ${index + 1}`;
            });
        }

        function collectManualTestCases() {
            const cases = [];
            document.querySelectorAll('.manual-case-item').forEach(item => {
                const input = item.querySelector('.manual-case-input').value;
                const output = item.querySelector('.manual-case-output').value;
                if (input.trim() || output.trim()) {
                    cases.push({ input_data: input, output_data: output });
                }
            });
            return cases;
        }

        function adjustOptionCount(delta, presetTexts = null, presetChecked = null) {
            const type = document.getElementById('qType').value;
            const container = document.getElementById('dynamicOptionsContainer');
            if (!container || !['single', 'multiple'].includes(type)) return;

            let optionCount = presetTexts ? presetTexts.length : container.querySelectorAll('.option-row').length;
            if (!presetTexts) {
                optionCount = Math.max(2, Math.min(currentOptionLetters.length, optionCount + delta));
            }

            const currentTexts = presetTexts || Array.from(container.querySelectorAll('.opt-text-input')).map(input => input.value);
            const checkedSet = new Set(
                presetChecked || Array.from(container.querySelectorAll('input[name="correctAnswer"]:checked')).map(input => input.value)
            );

            container.innerHTML = '';
            for (let i = 0; i < optionCount; i += 1) {
                const letter = currentOptionLetters[i];
                const inputType = type === 'single' ? 'radio' : 'checkbox';
                const checked = checkedSet.has(letter) ? 'checked' : '';
                const text = currentTexts[i] || '';
                container.innerHTML += `
                    <div class="option-row" data-letter="${letter}">
                        <span style="width:24px; font-weight:600; color:#334155;">${letter}.</span>
                        <input class="opt-text-input" type="text" value="${escapeHtml(text)}" placeholder="请输入选项内容">
                        <input type="${inputType}" name="correctAnswer" value="${letter}" ${checked}>
                    </div>
                `;
            }
        }

        function toggleQTypeFields() {
            const type = document.getElementById('qType').value;
            const objectiveFields = document.getElementById('objectiveFields');
            const codeFields = document.getElementById('codeFields');
            
            if(type === 'code' || type === 'blank') {
                objectiveFields.style.display = 'none';
                if(type === 'code') {
                    codeFields.style.display = 'block';
                    if (!document.querySelector('.manual-case-item')) {
                        addManualTestCase();
                    }
                } else {
                    codeFields.style.display = 'none';
                    objectiveFields.style.display = 'block';
                    document.getElementById('dynamicOptionsGroup').innerHTML = `
                        <div class="form-group" id="blankAnswerWrapper">
                            <label>配置填空题精确文本标准答案</label>
                            <input type="text" id="qBlankAnswer" style="width:100%; margin-top:0.4rem;" placeholder="请输入填空题绝对匹配的标准答案">
                        </div>
                    `;
                }
            } else {
                document.getElementById('objectiveFields').style.display = 'block';
                codeFields.style.display = 'none';
                
                document.getElementById('objectiveFields').innerHTML = `
                    <div class="form-group" id="dynamicOptionsGroup">
                        <label style="display:flex; justify-content:space-between; align-items:center;">
                            <span>备选项配置（勾选设定标准答案）</span>
                            <div>
                                <button class="btn btn-sm" type="button" style="background:#64748b;" onclick="adjustOptionCount(1)">添加选项</button>
                                <button class="btn btn-sm" type="button" style="background:#e2e8f0; color:#334155; margin-left:0.25rem;" onclick="adjustOptionCount(-1)">删除选项</button>
                            </div>
                        </label>
                        <div id="dynamicOptionsContainer" style="margin-top: 0.5rem;"></div>
                    </div>
                `;
                adjustOptionCount(4); 
            }
        }

        function selectQuestion(qId, index) {
            document.querySelectorAll('.q-grid .q-grid-item').forEach(i => i.classList.remove('active'));
            document.getElementById(`q-nav-${qId}`).classList.add('active');
            
            const q = currentExamQuestions[index];
            document.getElementById('formModeTitle').innerText = `当前模式：修改/编辑第 ${index + 1} 题`;
            document.getElementById('currentQuestionId').value = q.id;
            
            document.getElementById('qType').value = q.question_type;
            document.getElementById('qContent').value = q.content;
            document.getElementById('qScore').value = q.max_score;
            document.getElementById('qZipFile').value = '';
            
            toggleQTypeFields();

            if(q.question_type === 'single' || q.question_type === 'multiple') {
                let rawOptionsStr = q.options || '';
                let items = rawOptionsStr.split(' ');
                let textValues = [];
                items.forEach(it => {
                    if(it.trim() && it.includes('.')) {
                        textValues.push(it.substring(2)); 
                    }
                });

                let checkedValues = [];
                if(q.standard_answer) checkedValues = q.standard_answer.split('');
                
                adjustOptionCount(0, textValues, checkedValues);

            } else if (q.question_type === 'blank') {
                const blankInput = document.getElementById('qBlankAnswer');
                if(blankInput) blankInput.value = q.standard_answer || '';
            } else if (q.question_type === 'code') {
                document.getElementById('qTimeLimit').value = q.time_limit || 1000;
                const manualContainer = document.getElementById('manualTestCasesContainer');
                manualContainer.innerHTML = '';
                if (q.test_cases && q.test_cases.length > 0) {
                    q.test_cases.forEach(testCase => addManualTestCase(testCase.input_data || '', testCase.output_data || ''));
                } else {
                    addManualTestCase();
                }
            }
            
            document.getElementById('btnSubmitQuestion').innerText = "保存题目修改";
        }

        function clearQuestionForm() {
            document.querySelectorAll('.q-grid .q-grid-item').forEach(i => i.classList.remove('active'));
            document.getElementById('formModeTitle').innerText = "当前模式：新建题目";
            document.getElementById('currentQuestionId').value = '';
            
            document.getElementById('qContent').value = '';
            document.getElementById('qScore').value = '';
            document.getElementById('qZipFile').value = '';
            const manualContainer = document.getElementById('manualTestCasesContainer');
            if (manualContainer) {
                manualContainer.innerHTML = '';
            }
            
            document.getElementById('qType').value = 'single';
            toggleQTypeFields();
            
            document.getElementById('btnSubmitQuestion').innerText = "确认添加此题";
        }

        function buildQuestionFormData() {
            const examId = document.getElementById('qExamSelect').value;
            const type = document.getElementById('qType').value;
            const content = document.getElementById('qContent').value;
            const score = document.getElementById('qScore').value;
            const qId = document.getElementById('currentQuestionId').value;

            if(!examId) throw new Error("必须先在顶部指定所属的操作考试！");
            if(!content.trim() || !score) throw new Error("基础描述内容与分值项不能为空！");

            let standardAnswer = "";
            let optionsCombinedStr = "";

            if(type === 'single' || type === 'multiple') {
                const container = document.getElementById('dynamicOptionsContainer');
                const rows = container.querySelectorAll('.option-row');
                const checkedBoxes = container.querySelectorAll('input[name="correctAnswer"]:checked');
                let ansArr = [];
                checkedBoxes.forEach(cb => ansArr.push(cb.value));
                standardAnswer = ansArr.sort().join("");

                let optionsArr = [];
                rows.forEach(r => {
                    let letter = r.getAttribute('data-letter');
                    let textVal = r.querySelector('.opt-text-input').value.trim() || '未命名备选项';
                    optionsArr.push(`${letter}.${textVal}`);
                });
                optionsCombinedStr = optionsArr.join(' ');
            } else if (type === 'blank') {
                standardAnswer = document.getElementById('qBlankAnswer').value.trim();
            }

            if (type !== 'code' && !standardAnswer) {
                throw new Error("非程序题型必须指定或勾选正确的标准答案！");
            }

            const fd = new FormData();
            fd.append('exam_id', examId);
            fd.append('question_type', type);
            fd.append('content', content);
            fd.append('max_score', score);
            if(qId) fd.append('question_id', qId);

            if(type === 'code') {
                fd.append('time_limit', document.getElementById('qTimeLimit').value);
                const zipFile = document.getElementById('qZipFile').files[0];
                if(zipFile) fd.append('zip_file', zipFile);
                fd.append('test_cases_json', JSON.stringify(collectManualTestCases()));
            } else {
                fd.append('options', optionsCombinedStr);
                fd.append('standard_answer', standardAnswer);
            }
            return fd;
        }

        async function saveQuestion() {
            try {
                const fd = buildQuestionFormData();
                const res = await fetch('/api/teacher/add_question', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message || data.detail);
                loadExamQuestions();
            } catch (error) {
                alert(error.message || '保存题目失败');
            }
        }

        async function saveBankQuestion() {
            try {
                const fd = buildQuestionFormData();
                fd.delete('exam_id');
                fd.delete('question_id');
                const res = await fetch('/api/teacher/save_bank_question', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message || data.detail);
                loadQuestionBank();
            } catch (error) {
                alert(error.message || '保存题库失败');
            }
        }

        function fillBankQuestionToForm(questionBankId) {
            const item = currentBankQuestions.find(entry => entry.id === questionBankId);
            if (!item) return;
            clearQuestionForm();
            document.getElementById('qType').value = item.question_type;
            toggleQTypeFields();
            document.getElementById('qContent').value = item.content || '';
            document.getElementById('qScore').value = item.max_score || '';
            if (item.question_type === 'code') {
                document.getElementById('qTimeLimit').value = item.time_limit || 1000;
                const manualContainer = document.getElementById('manualTestCasesContainer');
                manualContainer.innerHTML = '';
                (item.test_cases || []).forEach(testCase => addManualTestCase(testCase.input_data || '', testCase.output_data || ''));
                if (!(item.test_cases || []).length) addManualTestCase();
                return;
            }
            if (item.question_type === 'blank') {
                const blankInput = document.getElementById('qBlankAnswer');
                if (blankInput) blankInput.value = item.standard_answer || '';
                return;
            }
            const rawOptionsStr = item.options || '';
            const items = rawOptionsStr.split(' ');
            let textValues = [];
            items.forEach(it => {
                if(it.trim() && it.includes('.')) textValues.push(it.substring(2));
            });
            const checkedValues = item.standard_answer ? item.standard_answer.split('') : [];
            adjustOptionCount(0, textValues, checkedValues);
        }

        async function addBankQuestionToPool(questionBankId) {
            const examId = document.getElementById('qExamSelect').value;
            if (!examId) { alert('先选择考试'); return; }
            const fd = new URLSearchParams();
            fd.append('exam_id', examId);
            fd.append('question_bank_id', questionBankId);
            const res = await fetch('/api/teacher/add_pool_question', { method: 'POST', body: fd });
            const data = await res.json();
            alert(data.message || data.detail);
            loadExamQuestionPool();
        }

        async function removePoolQuestion(poolId) {
            const fd = new URLSearchParams();
            fd.append('pool_id', poolId);
            const res = await fetch('/api/teacher/remove_pool_question', { method: 'POST', body: fd });
            const data = await res.json();
            alert(data.message || data.detail);
            loadExamQuestionPool();
        }

        async function generateRandomExamPaper() {
            const examId = document.getElementById('qExamSelect').value;
            if (!examId) { alert('先选择考试'); return; }
            const fd = new URLSearchParams();
            fd.append('exam_id', examId);
            fd.append('single_count', document.getElementById('randomSingleCount').value || 0);
            fd.append('multiple_count', document.getElementById('randomMultipleCount').value || 0);
            fd.append('blank_count', document.getElementById('randomBlankCount').value || 0);
            fd.append('code_count', document.getElementById('randomCodeCount').value || 0);
            const res = await fetch('/api/teacher/generate_random_exam', { method: 'POST', body: fd });
            const data = await res.json();
            alert(data.message || data.detail);
            loadExamQuestions();
            loadExams();
        }

        async function exportCurrentPaper() {
            const examId = document.getElementById('qExamSelect').value;
            if(!examId) { alert("先在题库页选择一场考试"); return; }
            window.location.href = `/api/teacher/export_paper?exam_id=${examId}`;
        }

        async function importPaperFile() {
            const fileInput = document.getElementById('paperImportFile');
            const file = fileInput.files[0];
            if (!file) return;

            const fd = new FormData();
            fd.append('file', file);

            try {
                const res = await fetch('/api/teacher/import_paper', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message || data.detail);
                fileInput.value = '';
                loadExamSelects();
                loadExams();
                document.getElementById('scoreExamId').value = data.exam_id || document.getElementById('scoreExamId').value;
            } catch (e) {
                alert("导入卷子失败，请检查 JSON 文件格式");
            }
        }


        async function modifyScore() {
            const exId = document.getElementById('modExamId').value;
            const sId = document.getElementById('modStudentId').value;
            const qIdx = document.getElementById('modQuestionIdx').value;
            const score = document.getElementById('modScore').value;

            if(!exId || !sId.trim() || !qIdx || !score) { alert("请完整填写考试号、学生学号、题目序号及新分数！"); return; }

            const fd = new URLSearchParams();
            fd.append('exam_id', exId);
            fd.append('student_id', sId.trim());
            fd.append('question_index', qIdx);
            fd.append('final_score', score);

            try {
                const res = await fetch('/api/teacher/modify_score', { method: 'POST', body: fd });
                const data = await res.json();
                alert(data.message || data.detail);
                
                document.getElementById('modQuestionIdx').value = '';
                document.getElementById('modScore').value = '';
                
                if(document.getElementById('scoreDetailBox').style.display === 'block') {
                    queryStudentSingleScores();
                }
            } catch(e) { alert("请求失败，请核对输入参数的合规性"); }
        }

        async function queryStudentSingleScores() {
            const exId = document.getElementById('queryExamId').value;
            const sId = document.getElementById('queryStudentId').value;
            
            if(!exId || !sId.trim()) { alert("查询所需考试ID与学号参数不全"); return; }
            
            try {
                const res = await fetch(`/api/teacher/student_scores?exam_id=${exId}&student_id=${sId.trim()}`);
                const result = await res.json();
                
                if(result.status !== 'success') {
                    alert(result.detail || "数据抓取遇到障碍");
                    return;
                }
                
                document.getElementById('scoreDetailTitle').innerHTML = `考生姓名：<strong>${result.student_name}</strong>（学号: ${sId.trim()}）的每道题得分细析表：`;
                const tbody = document.getElementById('scoreDetailTableBody');
                tbody.innerHTML = '';
                
                result.scores.forEach(s => {
                    let typeZH = '选择题';
                    if(s.question_type === 'blank') typeZH = '填空题';
                    if(s.question_type === 'code') typeZH = '程序设计题';

                    tbody.innerHTML += `
                        <tr>
                            <td>第 ${s.question_index} 题</td>
                            <td><span class="badge badge-gray">${typeZH}</span></td>
                            <td><strong style="color:var(--primary);">${s.final_score} 分</strong></td>
                            <td>${s.max_score} 分</td>
                            <td><span class="badge ${s.status==='评测通过'||s.status==='AC'?'badge-green':'badge-red'}">${s.status}</span></td>
                        </tr>
                    `;
                });
                document.getElementById('scoreDetailBox').style.display = 'block';
            } catch(e) { alert("学生单题信息调取断流，请确保学号白名单已存在"); }
        }

        function downloadExcel() {
            const examId = document.getElementById('scoreExamId').value;
            if(!examId) { alert("请输入考试ID"); return; }
            window.location.href = `/api/teacher/export_scores?exam_id=${examId}`;
        }

        function downloadAnswersExcel() {
            const examId = document.getElementById('scoreExamId').value;
            if(!examId) { alert("请输入考试ID"); return; }
            window.location.href = `/api/teacher/export_answers?exam_id=${examId}`;
        }

        window.onload = function() {
            loadClassesCache().then(() => {
                loadExams();
                loadQuestionBank();
            });
        };
