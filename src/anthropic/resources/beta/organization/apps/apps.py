from __future__ import annotations

from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from .projects.projects import (
    Projects,
    AsyncProjects,
    ProjectsWithRawResponse,
    AsyncProjectsWithRawResponse,
    ProjectsWithStreamingResponse,
    AsyncProjectsWithStreamingResponse,
)
from .project_tag_keys.project_tag_keys import (
    ProjectTagKeys,
    AsyncProjectTagKeys,
    ProjectTagKeysWithRawResponse,
    AsyncProjectTagKeysWithRawResponse,
    ProjectTagKeysWithStreamingResponse,
    AsyncProjectTagKeysWithStreamingResponse,
)

__all__ = ["Apps", "AsyncApps"]


class Apps(SyncAPIResource):
    @cached_property
    def project_tag_keys(self) -> ProjectTagKeys:
        return ProjectTagKeys(self._client)

    @cached_property
    def projects(self) -> Projects:
        return Projects(self._client)

    @cached_property
    def with_raw_response(self) -> AppsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AppsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AppsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AppsWithStreamingResponse(self)


class AsyncApps(AsyncAPIResource):
    @cached_property
    def project_tag_keys(self) -> AsyncProjectTagKeys:
        return AsyncProjectTagKeys(self._client)

    @cached_property
    def projects(self) -> AsyncProjects:
        return AsyncProjects(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncAppsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAppsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncAppsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncAppsWithStreamingResponse(self)


class AppsWithRawResponse:
    def __init__(self, apps: Apps) -> None:
        self._apps = apps

    @cached_property
    def project_tag_keys(self) -> ProjectTagKeysWithRawResponse:
        return ProjectTagKeysWithRawResponse(self._apps.project_tag_keys)

    @cached_property
    def projects(self) -> ProjectsWithRawResponse:
        return ProjectsWithRawResponse(self._apps.projects)


class AsyncAppsWithRawResponse:
    def __init__(self, apps: AsyncApps) -> None:
        self._apps = apps

    @cached_property
    def project_tag_keys(self) -> AsyncProjectTagKeysWithRawResponse:
        return AsyncProjectTagKeysWithRawResponse(self._apps.project_tag_keys)

    @cached_property
    def projects(self) -> AsyncProjectsWithRawResponse:
        return AsyncProjectsWithRawResponse(self._apps.projects)


class AppsWithStreamingResponse:
    def __init__(self, apps: Apps) -> None:
        self._apps = apps

    @cached_property
    def project_tag_keys(self) -> ProjectTagKeysWithStreamingResponse:
        return ProjectTagKeysWithStreamingResponse(self._apps.project_tag_keys)

    @cached_property
    def projects(self) -> ProjectsWithStreamingResponse:
        return ProjectsWithStreamingResponse(self._apps.projects)


class AsyncAppsWithStreamingResponse:
    def __init__(self, apps: AsyncApps) -> None:
        self._apps = apps

    @cached_property
    def project_tag_keys(self) -> AsyncProjectTagKeysWithStreamingResponse:
        return AsyncProjectTagKeysWithStreamingResponse(self._apps.project_tag_keys)

    @cached_property
    def projects(self) -> AsyncProjectsWithStreamingResponse:
        return AsyncProjectsWithStreamingResponse(self._apps.projects)
