from typing import List, Optional
from backend.models import Question, ResponseLog


class AdaptiveEngine:
    @staticmethod
    def calculate_target_utility(question: Question, theta: float, tau: float, w1: float = 0.5, w2: float = 0.3,
                                 w3: float = 0.2) -> float:
        """
        Розрахунок цільової функції відхилення U(q):
        U(q) = w1 * |theta - Difficulty_q| + w2 * (1 - SuccessRate_q) + w3 * |tau - AvgTime_q|
        """
        diff_error = abs(theta - question.difficulty)
        failure_rate = 1.0 - question.success_rate

        # Нормалізуємо середній час питання (припускаючи ліміт у 60 секунд)
        norm_q_time = min(question.avg_time / 60.0, 1.0)
        time_error = abs(tau - norm_q_time)

        return w1 * diff_error + w2 * failure_rate + w3 * time_error

    @staticmethod
    def select_next_question(questions: List[Question], passed_ids: List[int], theta: float,
                             past_logs: List[ResponseLog]) -> Optional[Question]:
        """
        Багатокритеріальний динамічний підбір наступного питання
        """
        available_questions = [q for q in questions if q.id not in passed_ids]
        if not available_questions:
            return None

        # Розрахунок коефіцієнта швидкості відповідей студента на попередні питання
        if past_logs:
            total_norm_time = sum(min(log.time_taken / 60.0, 1.0) for log in past_logs)
            tau = total_norm_time / len(past_logs)
        else:
            tau = 0.5  # Збалансоване стартове значення

        best_question = None
        min_utility = float('inf')

        for q in available_questions:
            utility = AdaptiveEngine.calculate_target_utility(q, theta, tau)
            if utility < min_utility:
                min_utility = utility
                best_question = q

        return best_question

    @staticmethod
    def reestimate_theta(current_theta: float, score: float, time_taken: float, avg_time: float,
                         alpha: float = 0.1) -> float:
        """
        Динамічний перерахунок рівня знань (theta) з часовим штрафом:
        theta_new = theta_old + alpha * ( Score * (2 - t_fact / t_avg) - theta_old )
        """
        if avg_time <= 0:
            avg_time = 30.0

        time_ratio = time_taken / avg_time
        time_multiplier = 2.0 - time_ratio

        # Обмеження часового штрафу
        if time_multiplier < 0.2:
            time_multiplier = 0.2

        performance = score * time_multiplier
        new_theta = current_theta + alpha * (performance - current_theta)

        return max(0.0, min(1.0, new_theta))

    @staticmethod
    def calibrate_question_difficulty(question: Question, beta: float = 0.05, target_success: float = 0.6) -> float:
        """
        Пост-тестове калібрування складності питання на основі накопиченої статистики
        """
        if question.total_attempts <= 0:
            return question.difficulty

        actual_success_rate = question.correct_attempts / question.total_attempts
        delta = actual_success_rate - target_success

        # Якщо відсоток успіху більший/менше за цільовий, питання легше/складніше ніж очікувалось, складності коригується
        new_difficulty = question.difficulty - beta * delta
        return max(0.01, min(0.99, new_difficulty))