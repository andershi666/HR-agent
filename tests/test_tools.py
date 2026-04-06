# -*- coding: utf-8 -*-
"""
工具单元测试
"""

import pytest

from agent_core.tools.employee_tools import QueryEmployeeInfoTool, SearchEmployeesTool
from agent_core.tools.attendance_tools import QueryAttendanceTool, GetAttendanceSummaryTool
from agent_core.tools.leave_tools import CheckLeaveBalanceTool, SubmitLeaveRequestTool
from agent_core.tools.recruitment_tools import SearchCandidatesTool, AnalyzeResumeTool


class TestEmployeeTools:
    """员工信息工具测试"""

    def test_query_employee_info(self):
        """测试查询员工信息"""
        tool = QueryEmployeeInfoTool()
        result = tool._run(employee_id="EMP001")
        assert "张三" in result
        assert "技术部" in result

    def test_query_employee_info_not_found(self):
        """测试查询不存在的员工"""
        tool = QueryEmployeeInfoTool()
        result = tool._run(employee_id="NOTEXIST")
        assert "未知" in result

    def test_search_employees(self):
        """测试搜索员工"""
        tool = SearchEmployeesTool()
        result = tool._run(keyword="张三")
        assert "张三" in result

    def test_search_employees_with_department(self):
        """测试带部门筛选搜索"""
        tool = SearchEmployeesTool()
        result = tool._run(keyword="张三", department="技术部")
        assert "技术部" in result


class TestAttendanceTools:
    """考勤工具测试"""

    def test_query_attendance(self):
        """测试查询考勤"""
        tool = QueryAttendanceTool()
        result = tool._run(employee_id="EMP001", month="2026-03")
        assert "20 天" in result
        assert "迟到" in result

    def test_get_attendance_summary(self):
        """测试考勤汇总"""
        tool = GetAttendanceSummaryTool()
        result = tool._run(employee_id="EMP001", month="2026-03")
        assert "出勤率" in result
        assert "90.9%" in result


class TestLeaveTools:
    """请假工具测试"""

    def test_check_leave_balance(self):
        """测试查询假期余额"""
        tool = CheckLeaveBalanceTool()
        result = tool._run(employee_id="EMP001")
        assert "年假" in result
        assert "10 天" in result

    def test_submit_leave_request(self):
        """测试提交请假申请"""
        tool = SubmitLeaveRequestTool()
        result = tool._run(
            employee_id="EMP001",
            leave_type="年假",
            start_date="2026-04-10",
            end_date="2026-04-12",
            reason="个人事务",
        )
        assert "草稿" in result
        assert "确认" in result
        assert tool.requires_confirmation is True


class TestRecruitmentTools:
    """招聘工具测试"""

    def test_search_candidates(self):
        """测试搜索候选人"""
        tool = SearchCandidatesTool()
        result = tool._run(keywords="Python React")
        assert "15 位" in result

    def test_analyze_resume(self):
        """测试分析简历"""
        tool = AnalyzeResumeTool()
        result = tool._run(candidate_id="C001")
        assert "王五" in result
        assert "Python" in result
