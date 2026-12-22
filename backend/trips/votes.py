"""동행인 의견 모으기 (API 49~54). 규칙은 docs/spec.md 5번 "동행인 의견 모으기"에 있다.

여행을 만든 회원이 관광지 후보를 고르면 초대 링크가 생긴다. 링크를 가진 회원은 후보마다
찬성이나 반대를 고른다. 찬성이 더 많은 곳과, 동점인 곳 중 만든 회원이 고른 곳을 "가고 싶은
관광지"(Trip.wanted_attractions)에 넣는다. AI 일정은 가고 싶은 관광지를 먼저 넣는다.

링크로 들어온 사람에게는 여행 이름, 날짜, 도시, 후보, 참여한 사람의 별명만 보여 준다.
설문 답변, 숙소, 예산은 보여 주지 않는다.
"""
from django.db import transaction
from rest_framework import generics, serializers, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from places.models import Attraction

from .models import Trip, Vote, VoteBoard, VoteCandidate
from .stays import cities, stays_of
from .views import IsTripOwner

MAX_CANDIDATES = 30  # API 24의 "꼭 갈 관광지"와 같다.

AGREE, TIE, DISAGREE = 'agree', 'tie', 'disagree'


def result_of(agree, disagree):
    """찬성이 많으면 넣고, 반대가 많으면 빼고, 같으면(아무도 고르지 않은 곳도) 만든 회원이 정한다."""
    if agree == disagree:
        return TIE
    return AGREE if agree > disagree else DISAGREE


def board_data(board, user):
    """화면에 보여 줄 후보와 의견. 찬성이 많은 순, 같으면 반대가 적은 순"""
    trip = board.trip
    towns = cities(stays_of(trip))
    # 의견을 모으는 동안 여행지나 숙소 구간을 바꿨으면 이제 가지 않는 도시의 후보는 보여 주지 않는다.
    candidates = (
        board.candidates.filter(attraction__destination__in=towns)
        .select_related('attraction__destination').prefetch_related('votes__user')
    )
    rows, members = [], {}
    for candidate in candidates:
        votes = candidate.votes.all()
        agree = sum(vote.agree for vote in votes)
        disagree = len(votes) - agree
        members.update({vote.user_id: vote.user.nickname for vote in votes})
        place = candidate.attraction
        rows.append({
            'attraction': place.pk, 'name': place.name, 'category': place.category,
            'destination': place.destination_id, 'destination_name': place.destination.name,
            'agree': agree, 'disagree': disagree, 'result': result_of(agree, disagree),
            'my_vote': next((vote.agree for vote in votes if vote.user_id == user.pk), None),
        })
    members.pop(trip.user_id, None)
    return {
        'token': board.token,
        'trip': trip.pk,
        'title': trip.title,
        'start_date': trip.start_date,
        'end_date': trip.end_date,
        'cities': [town.name for town in towns],
        'owner': trip.user.nickname,
        'is_owner': trip.user_id == user.pk,
        # 의견을 낸 동행인의 별명. 여행을 만든 회원은 뺀다.
        'members': [members[key] for key in sorted(members)],
        'candidates': sorted(rows, key=lambda row: (-row['agree'], row['disagree'])),
    }


class CandidateSerializer(serializers.Serializer):
    """API 50 요청. 후보는 이 여행에서 묵는 도시의 관광지여야 한다."""

    attractions = serializers.ListField(
        child=serializers.IntegerField(min_value=1, max_value=2**63 - 1),
        min_length=1, max_length=MAX_CANDIDATES,
        error_messages={
            'min_length': '의견을 물어볼 관광지를 한 곳 이상 골라 주세요.',
            'max_length': f'관광지는 {MAX_CANDIDATES}곳까지 고를 수 있습니다.',
        },
    )

    def validate_attractions(self, value):
        found = set(
            Attraction.objects
            .filter(pk__in=value, destination__in=cities(stays_of(self.context['trip'])))
            .values_list('pk', flat=True)
        )
        if found != set(value):
            raise serializers.ValidationError('이 여행지에 속한 관광지를 골라 주세요.')
        return list(dict.fromkeys(value))


class OpinionSerializer(serializers.Serializer):
    attraction = serializers.IntegerField(min_value=1)
    agree = serializers.BooleanField()


class VoteSerializer(serializers.Serializer):
    """API 54 요청. 내 의견 전체. 넣지 않은 후보는 의견이 없는 것으로 본다."""

    votes = OpinionSerializer(many=True, max_length=MAX_CANDIDATES)

    def validate_votes(self, value):
        numbers = [vote['attraction'] for vote in value]
        if len(numbers) != len(set(numbers)):
            raise serializers.ValidationError('같은 관광지에 의견을 두 번 낼 수 없습니다.')
        if set(numbers) - self.context['candidates'].keys():
            raise serializers.ValidationError('후보에 없는 관광지입니다. 화면을 새로 고쳐 주세요.')
        return value


class ResultSerializer(serializers.Serializer):
    """API 52 요청. 동점인 곳 중 여행을 만든 회원이 가기로 정한 곳"""

    ties = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, default=list,
        max_length=MAX_CANDIDATES,
    )


class OwnerVoteView(generics.GenericAPIView):
    """여행을 만든 회원만 쓰는 API"""

    permission_classes = [IsAuthenticated, IsTripOwner]

    def get_trip(self, *, lock=False):
        trips = Trip.objects.select_related('user', 'destination')
        if lock:
            trips = Trip.objects.select_for_update()
        trip = get_object_or_404(trips, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, trip)
        return trip

    def get_board(self, trip):
        return get_object_or_404(VoteBoard.objects.select_related('trip__user'), trip=trip)


class TripVoteView(OwnerVoteView):
    """API 49~51. 의견 모으기 조회, 시작과 후보 바꾸기, 끝내기"""

    def get(self, request, pk):
        return Response(board_data(self.get_board(self.get_trip()), request.user))

    @transaction.atomic
    def put(self, request, pk):
        trip = self.get_trip(lock=True)
        if trip.destination is None:
            return Response(
                {'destination': ['여행지를 먼저 골라 주세요.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        data = CandidateSerializer(data=request.data, context={'trip': trip})
        data.is_valid(raise_exception=True)
        chosen = data.validated_data['attractions']
        board, created = VoteBoard.objects.get_or_create(trip=trip)
        # 남는 후보의 의견은 그대로 둔다.
        board.candidates.exclude(attraction__in=chosen).delete()
        kept = set(board.candidates.values_list('attraction', flat=True))
        VoteCandidate.objects.bulk_create(
            VoteCandidate(board=board, attraction_id=number)
            for number in chosen if number not in kept
        )
        return Response(
            board_data(board, request.user),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        self.get_board(self.get_trip()).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class VoteResultView(OwnerVoteView):
    """API 52. 모은 의견을 가고 싶은 관광지에 반영하기"""

    @transaction.atomic
    def post(self, request, pk):
        trip = self.get_trip(lock=True)
        board = board_data(self.get_board(trip), request.user)
        data = ResultSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        if not board['members']:
            return Response(
                {'detail': '아직 의견을 낸 동행인이 없습니다. 초대 링크를 다시 보내 주세요.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        results = {row['attraction']: row['result'] for row in board['candidates']}
        picked = set(data.validated_data['ties'])
        if any(results.get(number) != TIE for number in picked):
            return Response(
                {'ties': ['그사이 의견이 바뀌었습니다. 결과를 다시 확인해 주세요.']},
                status=status.HTTP_409_CONFLICT,
            )
        chosen = [number for number, result in results.items()
                  if result == AGREE or number in picked]
        before = set(trip.wanted_attractions.values_list('pk', flat=True))
        # 후보가 아니었던 가고 싶은 관광지는 그대로 둔다.
        after = (before - results.keys()) | set(chosen)
        trip.wanted_attractions.set(after)
        trip.excluded_attractions.remove(*chosen)  # 함께 가기로 한 곳은 다시 넣는다.
        if after != before:
            # 가고 싶은 관광지가 바뀌면 숙소 추천 점수가 맞지 않는다 (API 20과 같음).
            trip.lodging_recommendations.all().delete()
        return Response({'chosen': chosen, 'wanted_attractions': sorted(after)})


class VoteBoardView(APIView):
    """API 53, 54. 초대 링크로 들어온 회원의 후보 조회와 의견 내기"""

    def get_board(self):
        return get_object_or_404(
            VoteBoard.objects.select_related('trip__user', 'trip__destination'),
            token=self.kwargs['token'],
        )

    def get(self, request, token):
        return Response(board_data(self.get_board(), request.user))

    @transaction.atomic
    def put(self, request, token):
        board = self.get_board()
        candidates = {row.attraction_id: row for row in board.candidates.all()}
        data = VoteSerializer(data=request.data, context={'candidates': candidates})
        data.is_valid(raise_exception=True)
        Vote.objects.filter(candidate__board=board, user=request.user).delete()
        Vote.objects.bulk_create(
            Vote(candidate=candidates[vote['attraction']], user=request.user, agree=vote['agree'])
            for vote in data.validated_data['votes']
        )
        return Response(board_data(board, request.user))
