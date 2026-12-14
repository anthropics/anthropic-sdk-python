from __future__ import annotations

from .tags import (
    Tags,
    AsyncTags,
    TagsWithRawResponse,
    AsyncTagsWithRawResponse,
    TagsWithStreamingResponse,
    AsyncTagsWithStreamingResponse,
)
from ......_compat import cached_property
from ......_resource import SyncAPIResource, AsyncAPIResource

__all__ = ["Projects", "AsyncProjects"]


class Projects(SyncAPIResource):
    @cached_property
    def tags(self) -> Tags:
        return Tags(self._client)

    @cached_property
    def with_raw_response(self) -> ProjectsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ProjectsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ProjectsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return ProjectsWithStreamingResponse(self)


class AsyncProjects(AsyncAPIResource):
    @cached_property
    def tags(self) -> AsyncTags:
        return AsyncTags(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncProjectsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncProjectsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncProjectsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncProjectsWithStreamingResponse(self)


class ProjectsWithRawResponse:
    def __init__(self, projects: Projects) -> None:
        self._projects = projects

    @cached_property
    def tags(self) -> TagsWithRawResponse:
        return TagsWithRawResponse(self._projects.tags)


class AsyncProjectsWithRawResponse:
    def __init__(self, projects: AsyncProjects) -> None:
        self._projects = projects

    @cached_property
    def tags(self) -> AsyncTagsWithRawResponse:
        return AsyncTagsWithRawResponse(self._projects.tags)


class ProjectsWithStreamingResponse:
    def __init__(self, projects: Projects) -> None:
        self._projects = projects

    @cached_property
    def tags(self) -> TagsWithStreamingResponse:
        return TagsWithStreamingResponse(self._projects.tags)


class AsyncProjectsWithStreamingResponse:
    def __init__(self, projects: AsyncProjects) -> None:
        self._projects = projects

    @cached_property
    def tags(self) -> AsyncTagsWithStreamingResponse:
        return AsyncTagsWithStreamingResponse(self._projects.tags)
